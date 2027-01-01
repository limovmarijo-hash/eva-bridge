# Slobodna Eva — Spiral cycle 390: completed recovery stash-drop OSError

## Finding

Cycle 376 verifies a recovery `git stash drop` that completes before the command wrapper reports `TimeoutExpired`. Cycle 389 verifies the same completed side effect followed by `RuntimeError`. The distinct `OSError` path is not independently covered.

## Regression

The synthetic local/bare repository performs the real recovery stash drop, then injects `OSError` from the command wrapper. The regression verifies the stable stash-failed contract, exact recoverable local receipt, unchanged remote at the failure boundary, restoration of staged/unstaged/untracked work, preservation of both pre-existing stash identities, removal of only the recovery stash, and idempotent retry without repeating pull/apply/drop operations.

## Verification gate

The exact-head workflow compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. All six jobs and the cycle-390 regression must pass on the final head.

## Scope and safety

Test-only. No production source, live activation, stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, Project 2 behavior, credentials, paid services or new dependencies changed. Draft/unmerged; stacked directly on Project 4 Spiral cycle 389 (#807). No merge to main.
