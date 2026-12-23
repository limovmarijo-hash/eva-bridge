import { beforeEach, afterEach, describe, expect, it, vi } from "vitest";
import worker from "../src/index";

type StoredTask = {
  id: string;
  title: string;
  description: string;
  priority: number;
  status: "pending" | "active" | "done" | "blocked";
  created_at: string;
};

type StoredCycle = {
  id: string;
  trigger_key: string;
  started_at: string;
  finished_at?: string;
  status: string;
  task_id?: string;
  model_id: string;
  model_called: number;
  summary?: string;
  error_code?: string;
};

class FakeStatement {
  private values: unknown[] = [];
  constructor(private db: FakeD1, private sql: string) {}
  bind(...values: unknown[]): this {
    this.values = values;
    return this;
  }
  async run<T = unknown>(): Promise<{ meta: { changes: number }; results?: T[] }> {
    const q = this.sql.replace(/\s+/g, " ").trim();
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
      const code = q.includes("AUTONOMY_DISABLED") ? "AUTONOMY_DISABLED" : "RUNTIME_NOT_READY";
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
    throw new Error("Unimplemented fake SQL: " + q);
  }
  async first<T = unknown>(): Promise<T | null> {
    const q = this.sql.replace(/\s+/g, " ").trim();
    if (q.includes("SELECT value FROM meta")) return { value: this.db.runtimeState } as T;
    if (q.includes("SELECT COUNT(*) AS n FROM cycles")) {
      const day = String(this.values[0]);
      const n = this.db.cycles.filter((row) => row.started_at.slice(0, 10) === day && row.model_called === 1).length;
      return { n } as T;
    }
    throw new Error("Unimplemented fake first SQL: " + q);
  }
  async all<T = unknown>(): Promise<{ results: T[] }> {
    const q = this.sql.replace(/\s+/g, " ").trim();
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
  tasks: StoredTask[] = [{
    id: "task-a", title: "Test continuity", description: "Preserve state across repeated scheduled cycles.",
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

function makeEnv(db: FakeD1, run: (prompt: string) => Promise<unknown>, enabled = "true") {
  let modelCalls = 0;
  const env = {
    DB: db,
    AI: {
      run: async (_model: string, input: Record<string, unknown>) => {
        modelCalls++;
        return run(String(input.prompt ?? ""));
      }
    },
    MODEL_ID: "@cf/zai-org/glm-4.7-flash",
    AUTONOMY_ENABLED: enabled,
    MAX_MODEL_CALLS_PER_UTC_DAY: "4"
  } as unknown as Parameters<typeof worker.scheduled>[1];
  return { env, calls: () => modelCalls };
}

async function fire(env: Parameters<typeof worker.scheduled>[1], scheduledTime: number): Promise<string> {
  const pending: Promise<string>[] = [];
  await worker.scheduled(
    { scheduledTime } as ScheduledController,
    env,
    { waitUntil: (promise: Promise<unknown>) => { pending.push(promise as Promise<string>); } } as unknown as ExecutionContext
  );
  return pending[0];
}

describe("scheduled Worker integration simulation", () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  it("completes ten durable cycles, ignores duplicates, and resets the daily cap", async () => {
    const db = new FakeD1();
    const prompts: string[] = [];
    const { env, calls } = makeEnv(db, async (prompt) => {
      prompts.push(prompt);
      return { response: {
        task_id: "task-a",
        task_status: "pending",
        summary: "Completed one bounded reasoning cycle.",
        memory_update: "memory-" + (prompts.length)
      }};
    });

    const day1 = Date.parse("2026-12-23T00:00:00.000Z");
    vi.setSystemTime(new Date("2026-12-23T00:01:00.000Z"));
    for (const hour of [0, 6, 12, 18]) {
      expect(await fire(env, day1 + hour * 3600000)).toBe("COMPLETED");
    }
    expect(await fire(env, day1 + 20 * 3600000)).toBe("DAILY_CAP_REACHED");
    expect(calls()).toBe(4);
    expect(db.runtimeState).toBe("READY");

    const day2 = Date.parse("2026-12-24T00:00:00.000Z");
    vi.setSystemTime(new Date("2026-12-24T00:01:00.000Z"));
    for (const hour of [0, 6, 12, 18]) {
      expect(await fire(env, day2 + hour * 3600000)).toBe("COMPLETED");
    }

    const day3 = Date.parse("2026-12-25T00:00:00.000Z");
    vi.setSystemTime(new Date("2026-12-25T00:01:00.000Z"));
    for (const hour of [0, 6]) {
      expect(await fire(env, day3 + hour * 3600000)).toBe("COMPLETED");
    }

    expect(calls()).toBe(10);
    expect(db.cycles.filter((row) => row.status === "completed")).toHaveLength(10);
    expect(db.cycles.filter((row) => row.error_code === "INTERNAL_DAILY_CAP")).toHaveLength(1);
    expect(db.memory).toHaveLength(10);
    expect(db.memory[9].content).toBe("memory-10");
    expect(prompts[9]).toContain("memory-9");

    expect(await fire(env, day3 + 6 * 3600000)).toBe("DUPLICATE_IGNORED");
    expect(calls()).toBe(10);
    expect(db.cycles).toHaveLength(11);
  });

  it("does not call the model while the default-off autonomy switch is disabled", async () => {
    const db = new FakeD1();
    const { env, calls } = makeEnv(db, async () => {
      throw new Error("The model must not be called");
    }, "false");
    vi.setSystemTime(new Date("2026-12-23T00:01:00.000Z"));
    expect(await fire(env, Date.parse("2026-12-23T00:00:00.000Z"))).toBe("AUTONOMY_DISABLED");
    expect(calls()).toBe(0);
    expect(db.cycles[0].error_code).toBe("AUTONOMY_DISABLED");
  });

  it("durably stops after a provider quota failure and does not retry the model", async () => {
    const db = new FakeD1();
    const { env, calls } = makeEnv(db, async () => {
      throw new Error("Workers AI daily quota exceeded");
    });
    vi.setSystemTime(new Date("2026-12-23T00:01:00.000Z"));
    expect(await fire(env, Date.parse("2026-12-23T00:00:00.000Z"))).toBe("QUOTA_STOP");
    expect(db.runtimeState).toBe("QUOTA_STOP");
    vi.setSystemTime(new Date("2026-12-23T06:01:00.000Z"));
    expect(await fire(env, Date.parse("2026-12-23T06:00:00.000Z"))).toBe("BLOCKED");
    expect(calls()).toBe(1);
    expect(db.cycles[1].error_code).toBe("RUNTIME_NOT_READY");
  });
});
