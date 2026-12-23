import { describe, expect, it } from "vitest";
import { buildDecisionPrompt, extractModelPayload, isAutonomyEnabled, isQuotaOrBillingFailure, parseModelDecision } from "../src/engine";

describe("deployment safety switch", () => {
  it("is disabled unless explicitly set to the exact string true", () => {
    expect(isAutonomyEnabled(undefined)).toBe(false);
    expect(isAutonomyEnabled("false")).toBe(false);
    expect(isAutonomyEnabled("TRUE")).toBe(false);
    expect(isAutonomyEnabled("true")).toBe(true);
  });
});

describe("quota and billing guard", () => {
  it("recognizes quota, billing and paid-plan failures", () => {
    expect(isQuotaOrBillingFailure("Workers AI daily quota exceeded")).toBe(true);
    expect(isQuotaOrBillingFailure("This model requires a paid plan")).toBe(true);
    expect(isQuotaOrBillingFailure("payment required")).toBe(true);
  });

  it("does not classify ordinary application errors as billing failures", () => {
    expect(isQuotaOrBillingFailure("database connection interrupted")).toBe(false);
  });
});

describe("model output validation", () => {
  const ids = ["task-a", "task-b"];

  it("accepts a valid decision for an existing task", () => {
    expect(parseModelDecision(
      '{"task_id":"task-a","task_status":"done","summary":"Inspect quota docs","memory_update":"No deployment performed."}',
      ids
    )).toEqual({
      task_id: "task-a",
      task_status: "done",
      summary: "Inspect quota docs",
      memory_update: "No deployment performed."
    });
  });

  it("normalizes the Workers AI JSON response envelope", () => {
    const payload = { task_id: "task-a", task_status: "pending", summary: "Review", memory_update: "Persist" };
    expect(extractModelPayload({ response: payload })).toEqual(payload);
    expect(extractModelPayload({ response: JSON.stringify(payload) })).toBe(JSON.stringify(payload));
  });

  it("rejects invented task IDs, invalid states and unexpected properties", () => {
    expect(parseModelDecision(
      '{"task_id":"invented","task_status":"done","summary":"x","memory_update":"y"}',
      ids
    )).toBeNull();
    expect(parseModelDecision(
      '{"task_id":"task-a","task_status":"running","summary":"x","memory_update":"y"}',
      ids
    )).toBeNull();
    expect(parseModelDecision(
      '{"task_id":"task-a","task_status":"done","summary":"x","memory_update":"y","extra":"no"}',
      ids
    )).toBeNull();
  });

  it("rejects missing fields, empty strings, malformed JSON and oversized fields", () => {
    expect(parseModelDecision('{"task_id":"task-a"}', ids)).toBeNull();
    expect(parseModelDecision('not json', ids)).toBeNull();
    expect(parseModelDecision(
      { task_id: "task-a", task_status: "pending", summary: " ", memory_update: "valid" }, ids
    )).toBeNull();
    expect(parseModelDecision(
      { task_id: "task-a", task_status: "pending", summary: "x".repeat(1201), memory_update: "valid" }, ids
    )).toBeNull();
  });

  it("extracts JSON wrapped in harmless surrounding text", () => {
    expect(parseModelDecision(
      'Result: {"task_id":"task-b","task_status":"pending","summary":"Review","memory_update":"Keep state"} done',
      ids
    )?.task_id).toBe("task-b");
  });
});

describe("prompt boundary", () => {
  it("limits supplied task and memory text and forbids side effects and unsupported claims", () => {
    const prompt = buildDecisionPrompt([
      { id: "task-a", title: "t".repeat(500), description: "d".repeat(900), priority: 1 }
    ], ["m".repeat(900)]);
    expect(prompt).toContain("Do not request secrets");
    expect(prompt).toContain("no web browser");
    expect(prompt).toContain("task-a");
    expect(prompt.length).toBeLessThan(2500);
  });
});
