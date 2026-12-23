import { beforeEach, afterEach, describe, expect, it, vi } from "vitest";
import worker from "../src/index";

type StoredTask = {
  id: string; title: string; description: string; priority: number;
  status: "pending" | "active" | "done" | "blocked"; created_at: string;
};
type StoredCycle = {
  id: string; trigger_key: string; started_at: string; finished_at?: string;
  status: string; task_id?: string; model_id: string; model_called: number;
  summary?: string; error_code?: string;
};

class FakeStatement {
  private values: unknown[] = [];
  constructor(private db: FakeD1, private sql: string) {}
  bind(...values: unknown[]): this { this.values = values; return this; }

  async run<T = unknown>(): Promise<{ meta: { changes: number }; results?: T[] }> {
    const q = this.sql.replace(/\\s+/g, " ").trim();
    const v = this.values;
    if (q.startsWith("INSERT OR IGNORE INTO cycles")) {
      const [id, trigger, started, model] = v as string[];
      if (this.db.cycles.some((row) => row.trigger_key === trigger)) return { meta: { changes: 0 } };
      this.db.cycles.push({ id, trigger_key: trigger, started_at: started, status: "running", model_id: model, model_called: 0 });
      return { meta: { changes: 1 } };
    }
    if (q.startsWith("UPDATE cycles SET model_called=1")) {
      const row = this.db.cycles.find((item) => item.id === v[0]);
      if (row) row.model_called = 1;
      return { meta: { changes: row ? 1 : 0 } };
    }
    if (q.startsWith("UPDATE cycles SET status='blocked'")) {
      const [finished, id] = v as string[];
      const code = q.includes("AUTONOMY_DISABLED") ? "AUTONOMY_DISABLED" :
        q.includes("RUNTIME_NOT_READY") ? "RUNTIME_NOT_READY" : "NO_ELIGIBLE_TASK";
      const row = this.db.cycles.find((item) => item.id === id);
      if (row) Object.assign(row, { status: "blocked", finished_at: finished, error_code: code });
      return { meta: { changes: row ? 1 : 0 } };
    }
    if (q.startsWith("UPDATE cycles SET status='quota_stop'")) {
      const [finished, id] = v as string[];
      const row = this.db.cycles.find((item) => item.id === id);
      if (row) Object.assign(row, { status: "quota_stop", finished_at: finished, error_code: "INTERNAL_DAILY_CAP" });
      return { meta: { changes: row ? 1 : 0 } };
    }
    if (q.startsWith("UPDATE cycles SET status='invalid_output'")) {
      const [finished, code, id] = v as string[];
      const row = this.db.cycles.find((item) => item.id === id);
      if (row) Object.assign(row, { status: "invalid_output", finished_at: finished, error_code: code });
      return { meta: { changes: row ? 1 : 0 } };
    }
    if (q.startsWith("UPDATE cycles SET status=?")) {
      const [status, finished, code, id] = v as string[];
      const row = this.db.cycles.find((item) => item.id === id);
      if (row) Object.assign(row, { status, finished_at: finished, error_code: code });
      return { meta: { changes: row ? 1 : 0 } };
    }
    if (q.startsWith("UPDATE cycles SET status='completed'")) {
      const [finished, taskId, summary, id] = v as string[];
      const row = this.db.cycles.find((item) => item.id === id);
      if (row) Object.assign(row, { status: "completed", finished_at: finished, task_id: taskId, summary });
      return { meta: { changes: row ? 1 : 0 } };
    }
    if (q.startsWith("UPDATE tasks SET status=?")) {
      const [status, updatedAt, id] = v as [StoredTask["status"], string, string];
      const row = this.db.tasks.find((item) => item.id === id);
      if (row) Object.assign(row, { status, updated_at: updatedAt });
      return { meta: { changes: row ? 1 : 0 } };
    }
    if (q.startsWith("INSERT OR IGNORE INTO tasks")) {
      const [id, title, description, priority, createdAt, updatedAt] = v as [string, string, string, number, string, string];
      if (!this.db.tasks.some((row) => row.id === id)) {
        this.db.tasks.push({ id, title, description, priority, status: "pending", created_at: createdAt, updated_at: updatedAt } as StoredTask);
      }
      return { meta: { changes: 1 } };
    }
    if (q.startsWith("INSERT INTO memory")) {
      const [createdAt, cycleId, content] = v as string[];
      this.db.memory.push({ created_at: createdAt, cycle_id: cycleId, content });
      return { meta: { changes: 1 } };
    }
    if (q.startsWith("INSERT INTO events")) {
      if (q.includes("'CYCLE_COMPLETED'")) {
        const [createdAt, cycleId, detail] = v as string[];
        this.db.events.push({ created_at: createdAt, cycle_id: cycleId, event_type: "CYCLE_COMPLETED", detail });
      } else {
        const [createdAt, cycleId, eventType, detail] = v as string[];
        this.db.events.push({ created_at: createdAt, cycle_id: cycleId, event_type: eventType, detail });
      }
      return { meta: { changes: 1 } };
    }
    if (q.startsWith("UPDATE meta SET value='QUOTA_STOP'")) {
      this.db.runtimeState = "QUOTA_STOP";
      return { meta: { changes: 1 } };
    }
    if (q.startsWith("UPDATE meta SET value='RUNNING'")) {
      this.db.chainState = "RUNNING";
      return { meta: { changes: 1 } };
    }
    if (q.startsWith("UPDATE meta SET value='PAUSED'")) {
      this.db.chainState = "PAUSED";
      return { meta: { changes: 1 } };
    }
    throw new Error("Unimplemented fake SQL: " + q);
  }

  async first<T = unknown>(): Promise<T | null> {
    const q = this.sql.replace(/\\s+/g, " ").trim();
    if (q.includes("SELECT value FROM meta")) {
      return { value: q.includes("chain_state") ? this.db.chainState : this.db.runtimeState } as T;
    }
    if (q.includes("SELECT COUNT(*) AS n FROM cycles")) {
      const day = String(this.values[0]);
      const n = this.db.cycles.filter((row) => row.started_at.slice(0, 10) === day && row.model_called === 1).length;
      return { n } as T;
    }
    if (q.includes("SELECT status FROM cycles WHERE trigger_key")) {
      const row = this.db.cycles.find((item) => item.trigger_key === this.values[0]);
      return row ? { status: row.status } as T : null;
    }
    throw new Error("Unimplemented fake first SQL: " + q);
  }

  async all<T = unknown>(): Promise<{ results: T[] }> {
    const q = this.sql.replace(/\\s+/g, " ").trim();
    if (q.startsWith("SELECT id, title, description, priority FROM tasks")) {
      const results = this.db.tasks
        .filter((row) => row.status === "pending" || row.status === "active")
        .sort((a, b) => b.priority - a.priority)
        .slice(0, 20)
        .map(({ id, title, description, priority }) => ({ id, title, description, priority }));
      return { results: results as T[] };
    }
    if (q.startsWith("SELECT content FROM memory")) {
      return { results: this.db.memory.slice(-8).reverse().map((row) => ({ content: row.content })) as T[] };
    }
    throw new Error("Unimplemented fake all SQL: " + q);
  }
}

class FakeD1 {
  runtimeState = "READY";
  chainState = "RUNNING";
  tasks: StoredTask[] = [{
    id: "task-a", title: "Test continuity", description: "Preserve state across repeated queue-driven cycles.",
    priority: 100, status: "pending", created_at: "2026-12-23T00:00:00.000Z"
  }];
  cycles: StoredCycle[] = [];
  memory: Array<{ created_at: string; cycle_id: string; content: string }> = [];
  events: Array<Record<string, string>> = [];
  prepare(sql: string): FakeStatement { return new FakeStatement(this, sql); }
  async batch(statements: FakeStatement[]): Promise<unknown[]> {
    const output = [];
    for (const statement of statements) output.push(await statement.run());
    return output;
  }
}

class FakeQueue {
  sent: Array<{ trigger_key: string }> = [];
  failNext = false;
  async send(body: { trigger_key: string }): Promise<void> {
    if (this.failNext) { this.failNext = false; throw new Error("queue write failed"); }
    this.sent.push(body);
  }
}

function makeEnv(db: FakeD1, queue: FakeQueue, run: (prompt: string) => Promise<unknown>, enabled = "true", cap = "100") {
  let modelCalls = 0;
  const env = {
    DB: db, CYCLE_QUEUE: queue,
    AI: { run: async (_model: string, input: Record<string, unknown>) => {
      modelCalls++;
      return run(String(input.prompt ?? ""));
    }},
    MODEL_ID: "@cf/zai-org/glm-4.7-flash",
    AUTONOMY_ENABLED: enabled,
    MAX_MODEL_CALLS_PER_UTC_DAY: cap,
    BOOTSTRAP_SECRET: "test-secret"
  } as unknown as Parameters<typeof worker.queue>[1];
  return { env, calls: () => modelCalls };
}

async function deliver(env: Parameters<typeof worker.queue>[1], triggerKey: string) {
  let acked = false;
  let retried = false;
  const message = {
    id: "msg-" + triggerKey, timestamp: new Date(), body: { trigger_key: triggerKey }, attempts: 1,
    ack: () => { acked = true; }, retry: () => { retried = true; }
  };
  await worker.queue(
    { queue: "eva-project-3-cycles", messages: [message] } as unknown as MessageBatch<{ trigger_key: string }>,
    env
  );
  return { acked, retried };
}

describe("queue-driven continuous Worker integration", () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  it("starts the next cycle immediately after each successful cycle and preserves memory", async () => {
    const db = new FakeD1();
    const queue = new FakeQueue();
    const prompts: string[] = [];
    const { env, calls } = makeEnv(db, queue, async (prompt) => {
      prompts.push(prompt);
      const tasksText = prompt.split("TASKS:\n")[1]?.split("\nRECENT MEMORY:")[0] ?? "[]";
      const currentTask = JSON.parse(tasksText) as Array<{ id: string }>;
      return { response: {
        task_id: currentTask[0].id, task_status: "done",
        summary: "Completed one bounded reasoning cycle.",
        memory_update: "memory-" + prompts.length,
        next_task: {
          title: "Follow-up " + prompts.length,
          description: "Perform the next bounded Project 3 reasoning and validation step.",
          priority: 90
        }
      }};
    });

    vi.setSystemTime(new Date("2026-12-23T00:01:00.000Z"));
    let key = "bootstrap-first";
    for (let n = 0; n < 10; n++) {
      const result = await deliver(env, key);
      expect(result.acked).toBe(true);
      expect(result.retried).toBe(false);
      expect(queue.sent).toHaveLength(1);
      key = queue.sent.shift()!.trigger_key;
    }
    expect(calls()).toBe(10);
    expect(db.cycles.filter((row) => row.status === "completed")).toHaveLength(10);
    expect(db.memory).toHaveLength(10);
    expect(db.memory[9].content).toBe("memory-10");
    expect(prompts[9]).toContain("memory-9");
    expect(db.tasks.filter((row) => row.id.startsWith("auto_"))).toHaveLength(10);
  });

  it("recovers a queue publish failure without repeating model inference", async () => {
    const db = new FakeD1();
    const queue = new FakeQueue();
    const { env, calls } = makeEnv(db, queue, async () => ({ response: {
      task_id: "task-a", task_status: "pending", summary: "Done", memory_update: "Persist",
      next_task: { title: "", description: "", priority: 0 }
    }}));
    queue.failNext = true;
    const first = await deliver(env, "bootstrap-retry");
    expect(first.retried).toBe(true);
    expect(calls()).toBe(1);
    const retry = await deliver(env, "bootstrap-retry");
    expect(retry.acked).toBe(true);
    expect(calls()).toBe(1);
    expect(queue.sent).toHaveLength(1);
  });

  it("stops at the internal daily cap and resumes through the daily recovery trigger", async () => {
    const db = new FakeD1();
    const queue = new FakeQueue();
    const { env, calls } = makeEnv(db, queue, async () => ({ response: {
      task_id: "task-a", task_status: "pending", summary: "Done", memory_update: "Persist",
      next_task: { title: "", description: "", priority: 0 }
    }}), "true", "2");
    vi.setSystemTime(new Date("2026-12-23T00:01:00.000Z"));
    await deliver(env, "cap-cycle-1");
    const next1 = queue.sent.shift()!.trigger_key;
    await deliver(env, next1);
    const next2 = queue.sent.shift()!.trigger_key;
    await deliver(env, next2);
    expect(calls()).toBe(2);
    expect(queue.sent).toHaveLength(0);

    const scheduled: Promise<void>[] = [];
    await worker.scheduled(
      { scheduledTime: Date.parse("2026-12-24T00:05:00.000Z") } as ScheduledController,
      env
    );
    expect(queue.sent).toEqual([{ trigger_key: "daily_resume_2026-12-24" }]);
  });

  it("does not call the model while autonomy is disabled", async () => {
    const db = new FakeD1();
    const queue = new FakeQueue();
    const { env, calls } = makeEnv(db, queue, async () => { throw new Error("must not call"); }, "false");
    await deliver(env, "disabled-cycle");
    expect(calls()).toBe(0);
    expect(queue.sent).toHaveLength(0);
  });

  it("stops the chain permanently after a provider quota failure", async () => {
    const db = new FakeD1();
    const queue = new FakeQueue();
    const { env, calls } = makeEnv(db, queue, async () => { throw new Error("Workers AI daily quota exceeded"); });
    await deliver(env, "quota-cycle");
    expect(calls()).toBe(1);
    expect(db.runtimeState).toBe("QUOTA_STOP");
    expect(queue.sent).toHaveLength(0);
    await worker.scheduled({ scheduledTime: Date.parse("2026-12-24T00:05:00.000Z") } as ScheduledController, env);
    expect(queue.sent).toHaveLength(0);
  });

  it("requires the bootstrap secret and supports explicit pause", async () => {
    const db = new FakeD1();
    const queue = new FakeQueue();
    const { env } = makeEnv(db, queue, async () => ({}));
    const denied = await worker.fetch(new Request("https://eva.invalid/start", { method: "POST" }), env);
    expect(denied.status).toBe(401);

    db.chainState = "IDLE";
    const started = await worker.fetch(new Request("https://eva.invalid/start", {
      method: "POST", headers: { Authorization: "Bearer test-secret" }
    }), env);
    expect(started.status).toBe(202);
    expect(db.chainState).toBe("RUNNING");
    expect(queue.sent).toHaveLength(1);

    const duplicateStart = await worker.fetch(new Request("https://eva.invalid/start", {
      method: "POST", headers: { Authorization: "Bearer test-secret" }
    }), env);
    expect(duplicateStart.status).toBe(409);
    expect(queue.sent).toHaveLength(1);

    const paused = await worker.fetch(new Request("https://eva.invalid/pause", {
      method: "POST", headers: { Authorization: "Bearer test-secret" }
    }), env);
    expect(paused.status).toBe(200);
    expect(db.chainState).toBe("PAUSED");
  });
});
