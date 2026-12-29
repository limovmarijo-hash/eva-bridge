# Project 4 — Spiral cycle 50: integrate result-window rejection over real Git relay

## Finding carried forward

Cycle 49 added immutable task-creation and current-observation timestamp checks to the result reader. Its focused transport tests covered results before task creation and results from the future, while the real Git CLI coordinator integration retained the successful same-thread, expiry, exact-deadline, and pre-deadline cases.

## Isolated integration regression

- Publish immutable tasks and synthetic results through a temporary bare Git repository.
- Exercise both invalid timestamp cases through the production coordinator and Git CLI transport:
  - completion one microsecond before immutable task creation;
  - completion one microsecond after the coordinator's UTC observation time.
- Require fail-closed rejection with the precise transport error codes.
- Retain the successful same-thread case, expiry precedence, exact-deadline failure, one-microsecond-before-deadline pending state, caller HEAD/branch/worktree invariants, and two-branch allowlist.

## Scope and evidence boundary

Test and CI wiring only. Temporary bare Git repository and synthetic results only. No private staging relay, Bridge dispatch, desktop/UI input, ActivationConsumer integration, or real ChatGPT round-trip.

No stable ten-minute activation, scheduler, local Windows configuration, SQLite/Ollama state, or `main` changes. Draft only; no merge, secrets, paid services, new dependencies, or financial activity.
