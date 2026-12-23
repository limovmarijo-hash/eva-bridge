# EVA Agent Loop — next implementation contract

Status: design specification only. No model inference or task execution is implemented by the heartbeat Worker yet.

## Primary objective

Turn the scheduled heartbeat into a sequence of short, recoverable work cycles. The system must continue from durable state after each Cron invocation; it must not pretend to run continuously between invocations.

## One invocation = one bounded cycle

1. Load and validate the versioned state.
2. Recover any task left in `running` by a previous interrupted invocation. Mark it retryable only when its idempotency key and retry count permit safe replay.
3. Select exactly one next task from the durable queue using deterministic priority: user-stated continuity objective first, then unblock deployment, then memory reliability, then evaluation/observability.
4. Execute one bounded step. Early versions may perform deterministic maintenance only; later versions may call an approved free-tier model adapter.
5. Persist the task result, checkpoint, timestamps, attempt count, and next recommended task before returning.
6. Emit structured logs with cycle ID, task ID, status, duration, and failure category. Never log secrets or full private memory.
7. End. The next Cron invocation resumes from persisted state.

## Durable state schema (versioned)

- `schema_version`: integer; migrations must be explicit.
- `cycle_count`: monotonically increasing successful cycle counter.
- `last_cycle`: cycle ID, started/finished timestamps, trigger, status.
- `active_task`: task ID, task type, idempotency key, attempt, checkpoint, lease expiry.
- `queue`: bounded list of task descriptors (IDs, objective, priority, status, created time).
- `completed_task_ids`: bounded recent deduplication window.
- `recent_events`: bounded operational history; rotate old entries.
- `limits`: daily inference budget, max task steps, max retries, last quota reset.
- `next_action`: short, evidence-backed handoff for the next invocation.

Keep the state small. Store detailed research artifacts separately; KV is not a relational database or an append-only event store.

## Failure and concurrency rules

- A cycle must be safe to retry after timeout or deployment interruption.
- Use a per-cycle ID and idempotency key; never increment completion counters before the result is persisted.
- KV is eventually consistent. Do not rely on read-modify-write as a strict distributed lock if multiple invocations can overlap. Use a Durable Object or another serialized coordinator if strict mutual exclusion becomes necessary.
- On malformed or unsupported state, stop task execution, preserve the raw value for diagnosis, and report a recoverable error. Do not silently reset history to zero.
- If a model call times out, returns malformed output, or exceeds the no-cost budget, save a failed/paused task and resume safely on a later cycle.
- Never let model output execute arbitrary shell commands, access secrets, deploy code, change billing, or perform live financial actions.

## Model adapter boundary

The core loop calls a narrow interface such as `runTaskStep({objective, checkpoint, budget})`. The adapter must:
- use a model explicitly confirmed eligible without a payment method on the account's Free plan;
- enforce a hard daily budget below the published free allocation;
- reject models that require paid billing;
- send only the minimum context needed for the selected task;
- return structured JSON: `status`, `summary`, `checkpoint`, `evidence`, `next_action`;
- treat generated claims as unverified until a tool or source independently confirms them.

A published free allocation is a ceiling, not a promise of availability or unlimited usage. The system must stop rather than upgrade or incur charges.

## Evidence and acceptance tests

A working autonomous loop is not established by a Cron counter alone. Require:
1. At least 3 consecutive Cron-triggered cycles across separate invocations.
2. At least 2 cycles that complete a real, bounded task step rather than heartbeat bookkeeping.
3. The second and third cycles demonstrably consume the prior cycle's saved checkpoint.
4. A forced failure/retry test proves no duplicate task completion or lost checkpoint.
5. Logs and state agree on cycle IDs, task IDs, and timestamps.
6. Free-plan limits are respected; no paid billing or credentials are introduced.

Until all criteria pass, describe the system as a scheduler/persistence prototype, not continuous autonomous operation.
