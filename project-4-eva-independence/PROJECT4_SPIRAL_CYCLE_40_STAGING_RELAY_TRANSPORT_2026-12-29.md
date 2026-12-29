# Project 4 — Spiral cycle 40: isolated staging relay task transport

## Finding carried forward

Cycles 38–39 build a fail-closed existing-thread task and independently test the Bridge UIA identity gate. The missing layer is the staging-only transport between that adapter and the Bridge's already configured request/result queues. The ActivationConsumer is not that transport and must remain disconnected.

## Isolated change

- Add a Git-backed writer/reader with injected backend contract for deterministic tests.
- Hard-bind writes to `requests-v2` and reads to `results-v2`; reject all other branch names in the concrete Git backend.
- Publish immutable task files with Git plumbing and a non-force fast-forward push; never switch or modify the caller's worktree.
- Treat an identical retry as idempotent and a conflicting task ID as a hard failure.
- Enforce schema-v2 existing-thread-only payloads and a maximum five-minute lifetime.
- Correlate result task IDs and accept only exact success/error envelopes.
- Distinguish `queued`, `pending`, `completed`, and `failed`; queue publication is never described as execution or successful sending.

## Verification boundary

Unit tests use an injected fake backend and cover branch isolation, idempotency, conflict, expiry, invalid operation/thread identity, missing result, result correlation, and terminal errors. Hosted CI does not prove access to the private staging relay, actual Bridge dispatch, local Chrome UIA, Enter delivery, or same-thread ChatGPT round-trip.

No ActivationConsumer wiring, stable queues, scheduler, stable ten-minute activation, local Windows configuration, SQLite/Ollama state, or `main` changes. Draft only; no merge, local install, paid services, new dependencies, secrets, or financial activity.
