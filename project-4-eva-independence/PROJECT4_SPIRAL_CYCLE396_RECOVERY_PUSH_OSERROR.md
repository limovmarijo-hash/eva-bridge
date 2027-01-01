# Slobodna Eva — Spiral cycle 396: completed recovery receipt-push OSError

## Finding
Cycle 377 verifies the final recovery receipt push when the real remote push completes and the wrapper then reports `TimeoutExpired`. Cycle 395 covers the same completed recovery push followed by `RuntimeError`. The initial receipt-push OSError path is covered separately by cycle 391; it does not exercise the final push after the recovery stash has been restored and removed.

## Regression
A synthetic local/bare repository performs the real initial push rejection, recovery stash/pull/apply/drop sequence, and final remote receipt push. Only after the recovery push succeeds does the test inject `OSError`. It verifies the stable `activation_receipt_push_failed` contract, exact remote receipt publication, preservation of staged/unstaged/untracked work and both pre-existing stash identities, removal only of the recovery stash, and idempotent retry that detects the published receipt without another push or stash operation.

## Verification gate
Dedicated exact-head CI compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. All six jobs and the cycle-396 regression must pass on the final head.

## Scope and safety
Test-only; production exception normalization is already present and unchanged. No live activation, stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, Project 2 behavior, credentials, paid services or new dependencies changed. Draft/unmerged; stacked directly on Project 4 Spiral cycle 395 (#826). No merge to main.
