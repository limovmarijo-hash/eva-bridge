# Project 4 — Spiral cycle 48: pre-deadline pending boundary over isolated Git relay

## Finding carried forward

Cycle 47 proved that a task with no Bridge result fails closed at the exact exclusive five-minute expiry deadline over the real Git CLI transport. The in-memory coordinator already had the same deadline behavior, but the immediately-before-deadline pending state had not been asserted over that transport.

## Isolated regression

- Create a fresh immutable task in the temporary bare Git relay.
- Publish no result for that task.
- Poll one microsecond before the five-minute deadline.
- Require the exact terminal observation to remain `pending`, not `task_expired`.
- Keep the paired exact-deadline assertion requiring `failed / task_expired`.
- Preserve the successful same-thread case, late synthetic-result rejection, caller HEAD/branch/worktree invariants, and two-branch remote allowlist.

## Scope and verification boundary

Test and CI wiring only. The temporary bare repository and synthetic task data do not access the private staging relay, dispatch EVA Local Bridge, send desktop/UI input, integrate ActivationConsumer, or prove a real ChatGPT round-trip.

No stable ten-minute activation, scheduler, local Windows configuration, SQLite/Ollama state, or `main` changes. No secrets, paid services, new dependencies, or financial activity. Draft only; no merge.
