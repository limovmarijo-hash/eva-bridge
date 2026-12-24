# Reciprocal GPT–EVA development loop

Status: completion callback, local durable outbox, and private-relay event publisher implemented; ChatGPT activation consumer and Lenovo end-to-end verification remain outstanding.

## Goal

EVA should be able to complete a bounded local task, preserve its result, and request a new development cycle in which GPT reviews the verified state and continues improving EVA. GPT remains an external development collaborator; EVA's local model remains the independent runtime. Neither side is assumed to think continuously between activations.

## Current implementation

`AutonomousTaskLoop` already selects and runs bounded tasks through the normal planner and permission-gated supervisor. Its optional `on_task_completed` callback is invoked only after:
1. the task has returned `completed`;
2. the compact completion record has been appended to the cycle result; and
3. the completion metadata has been passed to the configured durable task journal/backlog recorder.

The callback receives only these fields when present:
- `task_id`
- `objective`
- `summary`
- `status`
- `completed_steps`

Raw tool results, tool arguments, private memory, file contents, and secrets are deliberately excluded. If the callback fails, the loop returns `handoff_failed` with the task ID and exception type, then stops before selecting another objective. The already-completed task remains recorded; a consumer must use the task ID for idempotent retry.

## Intended end-to-end sequence

1. EVA completes one bounded task and records it in the local Project 4 task journal.
2. The completion callback emits a compact, uniquely identified development-handoff event.
3. A future relay adapter durably publishes that event to the private relay repository. It must use immutable event IDs, bounded payloads, expiry, retry-safe writes, and no secret-bearing content.
4. A separate activation consumer checks for pending handoffs and starts a new authorized GPT development interaction using the existing ChatGPT account/UI workflow.
5. GPT reads the latest confirmed project state, reviews the handoff, performs development work in a separate branch, adds tests, and reports evidence.
6. EVA or the user reviews and synchronizes the proposed changes; local tests run before any merge or deployment.
7. The consumer acknowledges the handoff only after the new development interaction has been successfully initiated and its correlation ID recorded.

## Event envelope proposal

The relay adapter should publish an envelope with a strict schema similar to:

```json
{
  "schema_version": 1,
  "event_id": "32 lowercase hexadecimal characters",
  "event_type": "eva.task.completed",
  "created_at": "UTC ISO-8601 timestamp",
  "expires_at": "UTC ISO-8601 timestamp",
  "task": {
    "task_id": "local durable task ID",
    "objective": "bounded objective",
    "summary": "short non-sensitive summary",
    "status": "completed",
    "completed_steps": 1
  },
  "source": {
    "project": "Project 4",
    "component": "autonomous_loop"
  }
}
```

The event schema is implemented in `development_handoff.py` and independently validated by `eva_local_bridge.py`. Reject unknown fields, oversized events, expired events, invalid IDs, and any payload containing credentials or raw tool output. Keep relay repositories private and do not treat private GitHub storage as end-to-end encrypted.

## Activation constraints

- A callback can emit an event; it cannot itself wake a ChatGPT model or resume a prior ChatGPT session.
- The current Local Bridge is a local allowlisted executor. It does not open a browser, control the desktop, or call ChatGPT.
- ChatGPT availability, account authentication, plan limits, browser state, and user-session state remain external dependencies.
- A host-side activation consumer must be a separate, explicitly installed component. It must prevent duplicate launches, preserve the existing Windows activation task and Chrome targeting, and use an explicit queue/acknowledgement protocol.
- No paid API, paid hosting, or paid model call may be introduced. Do not silently substitute an API key or external provider.
- The loop must be bounded and stop on approval gates, errors, repeated objectives, empty backlog, expired handoffs, or configured cycle limits.
- No approval may be inferred from a completion event. Source edits, installs, deletes, system changes, and other mutating actions remain subject to the existing permission model and user approval.

## Verification required before calling it automatic

1. Unit-test event schema validation, idempotency, expiry, duplicate delivery, retry after relay outage, and privacy filtering.
2. Verify that callback failure never marks a handoff as delivered.
3. Verify that one completion creates at most one GPT activation request.
4. Verify that activation failure leaves the event pending for safe retry.
5. Verify that an already-open ChatGPT session/window is not disrupted and existing Windows automation is unchanged.
6. Run a full Lenovo test with a harmless test event before enabling development-task handoffs.
7. Demonstrate at least two consecutive EVA task completions followed by two distinct GPT development activations, with audit records for each transition.

Until these checks pass, the correct status is **completion event reaches the private relay when the Local Bridge is running; automatic ChatGPT activation is not yet operational**.
