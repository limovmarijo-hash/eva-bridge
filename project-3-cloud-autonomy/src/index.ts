import { buildDecisionPrompt, extractModelPayload, isAutonomyEnabled, isQuotaOrBillingFailure, parseModelDecision, type TaskOption } from "./engine";

interface Env {
  DB: D1Database;
  AI: { run(model: string, input: Record<string, unknown>): Promise<unknown> };
  CYCLE_QUEUE: Queue<{ trigger_key: string }>;
  MODEL_ID: string;
  BOOTSTRAP_SECRET?: string;
  AUTONOMY_ENABLED?: string;
  MAX_MODEL_CALLS_PER_UTC_DAY?: string;
}

type TaskRow = TaskOption;

function nowIso(): string {
  return new Date().toISOString();
}

async function nextTriggerKey(triggerKey: string): Promise<string> {
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(triggerKey));
  const hex = Array.from(new Uint8Array(digest)).map((byte) => byte.toString(16).padStart(2, "0")).join("");
  return "chain_" + hex.slice(0, 40);
}

function authorized(request: Request, secret: string | undefined): boolean {
  if (!secret) return false;
  return request.headers.get("Authorization") === "Bearer " + secret;
}

function cycleId(triggerKey: string): string {
  return "cy_" + triggerKey.replace(/[^a-zA-Z0-9_-]/g, "_").slice(0, 80);
}

async function logEvent(db: D1Database, cycle: string | null, type: string, detail: string): Promise<void> {
  await db.prepare(
    "INSERT INTO events(created_at, cycle_id, event_type, detail) VALUES(?, ?, ?, ?)"
  ).bind(nowIso(), cycle, type, detail.slice(0, 1200)).run();
}

async function runCycle(env: Env, triggerKey: string): Promise<string> {
  const id = cycleId(triggerKey);
  const started = nowIso();
  const model = env.MODEL_ID || "@cf/zai-org/glm-4.7-flash";
  const reserve = await env.DB.prepare(
    "INSERT OR IGNORE INTO cycles(id, trigger_key, started_at, status, model_id, model_called) VALUES(?, ?, ?, 'running', ?, 0)"
  ).bind(id, triggerKey, started, model).run();

  if ((reserve.meta?.changes ?? 0) === 0) return "DUPLICATE_IGNORED";

  try {
    if (!isAutonomyEnabled(env.AUTONOMY_ENABLED)) {
      await env.DB.prepare(
        "UPDATE cycles SET status='blocked', finished_at=?, error_code='AUTONOMY_DISABLED' WHERE id=?"
      ).bind(nowIso(), id).run();
      await logEvent(env.DB, id, "BLOCKED", "Autonomy is disabled by the deployment safety switch; no model request made.");
      return "AUTONOMY_DISABLED";
    }

    const state = await env.DB.prepare(
      "SELECT value FROM meta WHERE key = 'runtime_state'"
    ).first<{ value: string }>();
    if (state?.value !== "READY") {
      await env.DB.prepare(
        "UPDATE cycles SET status='blocked', finished_at=?, error_code='RUNTIME_NOT_READY' WHERE id=?"
      ).bind(nowIso(), id).run();
      await logEvent(env.DB, id, "BLOCKED", "Runtime state is not READY.");
      return "BLOCKED";
    }

    const maxCalls = Math.max(1, Math.min(100, Number(env.MAX_MODEL_CALLS_PER_UTC_DAY || "100")));
    const today = new Date().toISOString().slice(0, 10);
    const usage = await env.DB.prepare(
      "SELECT COUNT(*) AS n FROM cycles WHERE substr(started_at,1,10)=? AND model_called=1"
    ).bind(today).first<{ n: number }>();
    if ((usage?.n ?? 0) >= maxCalls) {
      await env.DB.prepare(
        "UPDATE cycles SET status='quota_stop', finished_at=?, error_code='INTERNAL_DAILY_CAP' WHERE id=?"
      ).bind(nowIso(), id).run();
      await logEvent(env.DB, id, "DAILY_CAP_REACHED", "Internal daily cap reached; no model request made. The cap resets on the next UTC day.");
      return "DAILY_CAP_REACHED";
    }

    const tasksResult = await env.DB.prepare(
      "SELECT id, title, description, priority FROM tasks WHERE status IN ('pending','active') ORDER BY priority DESC, created_at ASC LIMIT 20"
    ).all<TaskRow>();
    const tasks = tasksResult.results ?? [];
    if (tasks.length === 0) {
      await env.DB.prepare(
        "UPDATE cycles SET status='blocked', finished_at=?, error_code='NO_ELIGIBLE_TASK' WHERE id=?"
      ).bind(nowIso(), id).run();
      await logEvent(env.DB, id, "BLOCKED", "No eligible task exists; refusing to invent work.");
      return "BLOCKED";
    }

    const memoryResult = await env.DB.prepare(
      "SELECT content FROM memory ORDER BY id DESC LIMIT 8"
    ).all<{ content: string }>();
    const memory = (memoryResult.results ?? []).reverse().map((row) => row.content);

    // Persist the attempt before calling the external model so failures count against the cap.
    await env.DB.prepare("UPDATE cycles SET model_called=1 WHERE id=?").bind(id).run();

    const modelResult = await env.AI.run(model, {
      prompt: buildDecisionPrompt(tasks, memory),
      max_completion_tokens: 350,
      response_format: {
        type: "json_schema",
        json_schema: {
          name: "eva_cycle_decision",
          strict: true,
          schema: {
            type: "object",
            properties: {
              task_id: { type: "string" },
              task_status: { type: "string", enum: ["pending", "done", "blocked"] },
              summary: { type: "string" },
              memory_update: { type: "string" },
              next_task: {
                type: "object",
                properties: {
                  title: { type: "string" },
                  description: { type: "string" },
                  priority: { type: "integer", minimum: 0, maximum: 100 }
                },
                required: ["title", "description", "priority"],
                additionalProperties: false
              }
            },
            required: ["task_id", "task_status", "summary", "memory_update", "next_task"],
            additionalProperties: false
          }
        }
      }
    });
    const decision = parseModelDecision(extractModelPayload(modelResult), tasks.map((task) => task.id), tasks.length === 1);
    if (!decision) {
      await env.DB.prepare(
        "UPDATE cycles SET status='invalid_output', finished_at=?, error_code='MODEL_OUTPUT_REJECTED' WHERE id=?"
      ).bind(nowIso(), id).run();
      await logEvent(env.DB, id, "INVALID_OUTPUT", "Model output failed strict schema or task-ID validation.");
      return "INVALID_OUTPUT";
    }

    const selected = tasks.find((task) => task.id === decision.task_id)!;
    const completedAt = nowIso();
    const writes = [
      env.DB.prepare(
        "UPDATE cycles SET status='completed', finished_at=?, task_id=?, summary=? WHERE id=?"
      ).bind(completedAt, selected.id, decision.summary, id),
      env.DB.prepare(
        "UPDATE tasks SET status=?, updated_at=? WHERE id=?"
      ).bind(decision.task_status, completedAt, selected.id),
      env.DB.prepare(
        "INSERT INTO memory(created_at, cycle_id, content) VALUES(?, ?, ?)"
      ).bind(completedAt, id, decision.memory_update),
      env.DB.prepare(
        "INSERT INTO events(created_at, cycle_id, event_type, detail) VALUES(?, ?, ?, ?)"
      ).bind(completedAt, id, "CYCLE_COMPLETED", selected.id + " [" + decision.task_status + "]: " + decision.summary)
    ];
    if (decision.next_task) {
      const nextId = "auto_" + id;
      writes.push(env.DB.prepare(
        "INSERT OR IGNORE INTO tasks(id, title, description, priority, status, created_at, updated_at) VALUES(?, ?, ?, ?, 'pending', ?, ?)"
      ).bind(nextId, decision.next_task.title, decision.next_task.description, decision.next_task.priority, completedAt, completedAt));
      writes.push(env.DB.prepare(
        "INSERT INTO events(created_at, cycle_id, event_type, detail) VALUES(?, ?, ?, ?)"
      ).bind(completedAt, id, "TASK_CREATED", nextId + ": " + decision.next_task.title));
    }
    await env.DB.batch(writes);
    return "COMPLETED";
  } catch (error) {
    const message = error instanceof Error ? error.message : String(error);
    const quotaFailure = isQuotaOrBillingFailure(message);
    const status = quotaFailure ? "quota_stop" : "blocked";
    const code = quotaFailure ? "PROVIDER_QUOTA_OR_BILLING" : "CYCLE_ERROR";
    await env.DB.prepare(
      "UPDATE cycles SET status=?, finished_at=?, error_code=? WHERE id=?"
    ).bind(status, nowIso(), code, id).run();
    if (quotaFailure) {
      await env.DB.prepare(
        "UPDATE meta SET value='QUOTA_STOP', updated_at=? WHERE key='runtime_state'"
      ).bind(nowIso()).run();
    }
    await logEvent(env.DB, id, quotaFailure ? "QUOTA_STOP" : "BLOCKED", message);
    return quotaFailure ? "QUOTA_STOP" : "BLOCKED";
  }
}

export default {
  async scheduled(controller: ScheduledController, env: Env): Promise<void> {
    // Recovery only: resume a deliberately paused-by-budget chain after the UTC daily reset.
    const chain = await env.DB.prepare("SELECT value FROM meta WHERE key='chain_state'").first<{ value: string }>();
    const runtime = await env.DB.prepare("SELECT value FROM meta WHERE key='runtime_state'").first<{ value: string }>();
    if (chain?.value === "RUNNING" && runtime?.value === "READY") {
      const day = new Date(controller.scheduledTime).toISOString().slice(0, 10);
      await env.CYCLE_QUEUE.send({ trigger_key: "daily_resume_" + day });
    }
  },

  async queue(batch: MessageBatch<{ trigger_key: string }>, env: Env): Promise<void> {
    for (const message of batch.messages) {
      try {
        const chain = await env.DB.prepare("SELECT value FROM meta WHERE key='chain_state'").first<{ value: string }>();
        if (chain?.value !== "RUNNING") {
          message.ack();
          continue;
        }

        const triggerKey = message.body.trigger_key;
        const result = await runCycle(env, triggerKey);
        let completed = result === "COMPLETED";
        let priorStatus: string | null = null;

        // A queue delivery can be retried after the cycle committed but before its next
        // message was published. Recover that case without repeating model inference.
        if (result === "DUPLICATE_IGNORED") {
          const prior = await env.DB.prepare(
            "SELECT status FROM cycles WHERE trigger_key=?"
          ).bind(triggerKey).first<{ status: string }>();
          priorStatus = prior?.status ?? null;
          completed = priorStatus === "completed";
        }

        if (!completed && result !== "DAILY_CAP_REACHED" && result !== "DUPLICATE_IGNORED") {
          await env.DB.prepare("UPDATE meta SET value='PAUSED', updated_at=? WHERE key='chain_state'").bind(nowIso()).run();
        } else if (result === "DUPLICATE_IGNORED" && priorStatus && priorStatus !== "completed") {
          await env.DB.prepare("UPDATE meta SET value='PAUSED', updated_at=? WHERE key='chain_state'").bind(nowIso()).run();
        }

        if (completed) {
          const stillRunning = await env.DB.prepare(
            "SELECT value FROM meta WHERE key='chain_state'"
          ).first<{ value: string }>();
          if (stillRunning?.value === "RUNNING") {
            await env.CYCLE_QUEUE.send({ trigger_key: await nextTriggerKey(triggerKey) });
          }
        }
        message.ack();
      } catch {
        message.retry({ delaySeconds: 30 });
      }
    }
  },

  async fetch(request: Request, env: Env): Promise<Response> {
    const url = new URL(request.url);
    if (request.method === "GET" && url.pathname === "/health") {
      const chain = await env.DB.prepare("SELECT value FROM meta WHERE key='chain_state'").first<{ value: string }>();
      const runtime = await env.DB.prepare("SELECT value FROM meta WHERE key='runtime_state'").first<{ value: string }>();
      return Response.json({
        service: "eva-project-3",
        version: "0.2.0",
        chain_state: chain?.value ?? "UNKNOWN",
        runtime_state: runtime?.value ?? "UNKNOWN"
      });
    }

    if ((url.pathname === "/start" || url.pathname === "/pause") && request.method === "POST") {
      if (!authorized(request, env.BOOTSTRAP_SECRET)) {
        return new Response("Unauthorized", { status: 401 });
      }
      const runtime = await env.DB.prepare("SELECT value FROM meta WHERE key='runtime_state'").first<{ value: string }>();
      if (runtime?.value !== "READY") {
        return Response.json({ error: "Runtime is not READY; refusing to start." }, { status: 423 });
      }

      if (url.pathname === "/pause") {
        await env.DB.prepare("UPDATE meta SET value='PAUSED', updated_at=? WHERE key='chain_state'").bind(nowIso()).run();
        return Response.json({ chain_state: "PAUSED" });
      }

      const currentChain = await env.DB.prepare("SELECT value FROM meta WHERE key='chain_state'").first<{ value: string }>();
      if (currentChain?.value === "RUNNING") {
        return Response.json({ chain_state: "RUNNING", message: "The autonomous chain is already active." }, { status: 409 });
      }
      await env.DB.prepare("UPDATE meta SET value='RUNNING', updated_at=? WHERE key='chain_state'").bind(nowIso()).run();
      try {
        await env.CYCLE_QUEUE.send({ trigger_key: "bootstrap_" + crypto.randomUUID() });
      } catch {
        await env.DB.prepare("UPDATE meta SET value='PAUSED', updated_at=? WHERE key='chain_state'").bind(nowIso()).run();
        return Response.json({ error: "Could not enqueue the first cycle; chain paused safely." }, { status: 503 });
      }
      return Response.json({ chain_state: "RUNNING", message: "Initial cycle queued; successful cycles enqueue their successor." }, { status: 202 });
    }

    return new Response("Not found", { status: 404 });
  }
};
