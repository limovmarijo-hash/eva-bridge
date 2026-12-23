export type ModelDecision = {
  task_id: string;
  task_status: "pending" | "done" | "blocked";
  summary: string;
  memory_update: string;
};

export type TaskOption = {
  id: string;
  title: string;
  description: string;
  priority: number;
};

const MAX_FIELD_LENGTH = 1200;

export function isAutonomyEnabled(value: string | undefined): boolean {
  return value === "true";
}

export function isQuotaOrBillingFailure(message: string): boolean {
  const value = message.toLowerCase();
  return [
    "quota", "billing", "payment", "paid plan", "exceeded", "insufficient neurons",
    "rate limit", "limit exceeded", "not entitled", "requires a paid"
  ].some((term) => value.includes(term));
}

export function extractModelPayload(result: unknown): unknown {
  if (typeof result === "string") return result;
  if (result && typeof result === "object") {
    const obj = result as Record<string, unknown>;
    if (typeof obj.response === "string" || (obj.response && typeof obj.response === "object")) return obj.response;
    if (typeof obj.output === "string" || (obj.output && typeof obj.output === "object")) return obj.output;
  }
  return result;
}

export function parseModelDecision(raw: unknown, allowedTaskIds: string[]): ModelDecision | null {
  let value: unknown = raw;
  if (typeof value === "string") {
    const trimmed = value.trim().replace(/^\uFEFF/, "");
    try {
      value = JSON.parse(trimmed);
    } catch {
      const match = trimmed.match(/\{[\s\S]*\}/);
      if (!match) return null;
      try {
        value = JSON.parse(match[0]);
      } catch {
        return null;
      }
    }
  }

  if (!value || typeof value !== "object" || Array.isArray(value)) return null;
  const item = value as Record<string, unknown>;
  const allowedFields = ["task_id", "task_status", "summary", "memory_update"];
  if (Object.keys(item).some((key) => !allowedFields.includes(key))) return null;
  if (typeof item.task_id !== "string" || !allowedTaskIds.includes(item.task_id)) return null;
  if (item.task_status !== "pending" && item.task_status !== "done" && item.task_status !== "blocked") return null;
  if (typeof item.summary !== "string" || typeof item.memory_update !== "string") return null;

  const summary = item.summary.trim();
  const memory_update = item.memory_update.trim();
  if (!summary || !memory_update) return null;
  if (summary.length > MAX_FIELD_LENGTH || memory_update.length > MAX_FIELD_LENGTH) return null;

  return { task_id: item.task_id, task_status: item.task_status, summary, memory_update };
}

export function buildDecisionPrompt(tasks: TaskOption[], recentMemory: string[]): string {
  const safeTasks = tasks.map((task) => ({
    id: task.id,
    title: task.title.slice(0, 200),
    description: task.description.slice(0, 500),
    priority: task.priority
  }));
  return [
    "You are the planning and reflection component of EVA Project 3, a zero-cost cloud autonomy prototype.",
    "Select exactly one task from the supplied task list. Do not invent IDs or tasks.",
    "Work only with the supplied task descriptions and memory. You have no web browser or external tools.",
    "Do not claim to have checked live services, executed code, deployed software, or verified facts not present in the input.",
    "Do not request secrets, make purchases, deploy software, contact people, trade, or perform external actions.",
    "Return only JSON with string fields task_id, task_status, summary, memory_update.",
    "task_status must be pending, done, or blocked. Use done only when the described reasoning step is actually complete; otherwise use pending.",
    "summary must state what was reasoned from available information and any uncertainty. memory_update must preserve useful state for the next cycle.",
    "TASKS:",
    JSON.stringify(safeTasks),
    "RECENT MEMORY:",
    JSON.stringify(recentMemory.map((entry) => entry.slice(0, 500)))
  ].join("\n");
}
