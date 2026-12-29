# Project 4 — Spiral cycle 49: reject result timestamps outside the task window

## Finding carried forward

Cycle 48 completed the real temporary Git CLI relay boundary checks for pre-deadline pending, exact-deadline expiry, late-success rejection, and the same-thread positive case. The result reader validated UTC timestamps and the exclusive expiry boundary, but did not compare a result's `completed_at` with the immutable task's `created_at` or the coordinator's current observation time.

## Isolated correction

- Pass the immutable task creation timestamp from the coordinator into the result reader.
- Reject any result timestamp earlier than task creation.
- Reject any otherwise-valid result timestamp later than the current UTC observation time.
- Preserve the exclusive expiry rule first: a success at or after expiry remains terminal `task_expired`, even when the poll observes it before its claimed completion timestamp.
- Keep terminal Bridge error results distinct from successful desktop-action results.

## Regression coverage

- Synthetic success before task creation is rejected.
- Synthetic success one second in the future is rejected.
- Existing success, correlated task identity, terminal error, expiry, pre-deadline pending, and real temporary Git CLI worktree/branch invariants remain covered.

## Scope and evidence boundary

Portable coordinator/transport validation and tests only. Temporary bare Git repository and synthetic results only. No private staging relay, Bridge dispatch, desktop/UI input, ActivationConsumer integration, or real ChatGPT round-trip.

No stable ten-minute activation, scheduler, local Windows configuration, SQLite/Ollama state, or `main` changes. Draft only; no merge, secrets, paid services, new dependencies, or financial activity.
