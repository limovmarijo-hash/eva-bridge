import { buildDecisionPrompt, extractModelPayload, isQuotaOrBillingFailure, parseModelDecision, type TaskOption } from "./engine";

interface Env {
  DB: D1Database;
  AI: { run(model: string, input: Record<string, unknown>): Promise<unknown> };
  MODEL_ID: string;
  MAX_MODEL_CALLS_PER_UTC_DAY?: string;
}

type TaskRow = TaskOption;

function nowIso(): string {
  return new Date().toISOString();
}

function cycleId(triggerKey: string): string {
  return "cy_" + triggerKey.replace(/[^a-zA-Z0-9_-]/g, "_").slice(0, 80);
}

function extractModelText(result: unknown): unknown {
  if (typeof result === "string") return result;
  if (result && typeof result === "object") {
    const obj = result as Record<string, unknown>;
    if (typeof obj.response === "string" || (obj.response && typeof obj.response === "object")) return obj.response;
    if (typeof obj.output === "string" || (obj.output && typeof obj.output === "object")) return obj.output;
  }
  return result;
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

    const maxCalls = Math.max(1, Math.min(8, Number(env.MAX_MODEL_CALLS_PER_UTC_DAY || "4")));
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
              memory_update: { type: "string" }
            },
            required: ["task_id", "task_status", "summary", "memory_update"],
            additionalProperties: false
          }
        }
      }
    });
    const decision = parseModelDecision(extractModelPayload(modelResult), tasks.map((task) => task.id));
    if (!decision) {
      await env.DB.prepare(
        "UPDATE cycles SET status='invalid_output', finished_at=?, error_code='MODEL_OUTPUT_REJECTED' WHERE id=?"
      ).bind(nowIso(), id).run();
      await logEvent(env.DB, id, "INVALID_OUTPUT", "Model output failed strict schema or task-ID validation.");
      return "INVALID_OUTPUT";
    }

    const selected = tasks.find((task) => task.id === decision.task_id)!;
    await env.DB.batch([
      env.DB.prepare(
        "UPDATE cycles SET status='completed', finished_at=?, task_id=?, summary=? WHERE id=?"
      ).bind(nowIso(), selected.id, decision.summary, id),
      env.DB.prepare(
        "UPDATE tasks SET status=?, updated_at=? WHERE id=?"
      ).bind(decision.task_status, nowIso(), selected.id),
      env.DB.prepare(
        "INSERT INTO memory(created_at, cycle_id, content) VALUES(?, ?, ?)"
      ).bind(nowIso(), id, decision.memory_update),
      env.DB.prepare(
        "INSERT INTO events(created_at, cycle_id, event_type, detail) VALUES(?, ?, 'CYCLE_COMPLETED', ?)"
      ).bind(nowIso(), id, selected.id + " [" + decision.task_status + "]: " + decision.summary)
    ]);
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
  async scheduled(controller: ScheduledController, env: Env, ctx: ExecutionContext): Promise<void> {
    const key = "cron_" + new Date(controller.scheduledTime).toISOString();
    ctx.waitUntil(runCycle(env, key));
  },

  async fetch(request: Request): Promise<Response> {
    const url = new URL(request.url);
    if (request.method === "GET" && url.pathname === "/health") {
      return Response.json({ service: "eva-project-3", version: "0.1.0", deploy_ready: false });
    }
    return new Response("Not found", { status: 404 });
  }
};
