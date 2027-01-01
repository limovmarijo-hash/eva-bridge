# Slobodna Eva — Spiral cycle 395: completed recovery receipt-push RuntimeError

## Finding
Cycle 377 verifies the final recovery receipt push when the real remote push completes and the wrapper then reports `TimeoutExpired`. The same recovery boundary also normalizes `RuntimeError`, but no matching post-side-effect regression was found in the reviewed Spiral stack. Cycle 386 covers the distinct initial receipt-push RuntimeError path, not the recovery push after stash restoration.

## Regression
A synthetic local/bare repository performs the real initial push rejection, recovery stash/pull/apply/drop sequence, and final remote receipt push. Only after the recovery push succeeds does the test inject RuntimeError. It verifies the stable `activation_receipt_push_failed` contract, exact remote receipt publication, preservation of staged/unstaged/untracked work and both pre-existing stash identities, removal only of the recovery stash, and idempotent retry that detects the published receipt without another push or stash operation.

## Verification gate
Dedicated exact-head CI compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. All six jobs and the cycle-395 regression must pass on the final head.

## Scope and safety
Test-only; production exception normalization is already present and unchanged. No live activation, stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, Project 2 behavior, credentials, paid services or new dependencies changed. Draft/unmerged; stacked directly on Project 4 Spiral cycle 394 (#821). No merge to main.
