# Slobodna Eva — Spiral cycle 392: completed recovery stash-apply OSError

## Finding

Cycle 374 verifies a recovery `git stash apply --index` that completes before the wrapper reports TimeoutExpired. Cycle 388 verifies the completed side effect followed by RuntimeError. The distinct OSError outcome is not independently covered.

## Regression

The synthetic local/bare repository performs the real recovery stash apply, then injects OSError. The test verifies the stable `activation_receipt_stash_failed` contract, preservation of the recoverable recovery stash and both pre-existing stash identities, restoration of staged/unstaged/untracked work, unchanged remote state at the failure boundary, and idempotent retry that does not repeat the completed apply.

The initial receipt push rejection remains a deliberate RuntimeError to enter the existing recovery path; the injected OSError occurs only after the actual stash apply completes.

## Verification gate

The exact-head workflow compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. All six jobs and the cycle-392 regression must pass on the final head.

## Scope and safety

Test-only. No production source, live activation, stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, Project 2 behavior, credentials, paid services or new dependencies changed. Draft/unmerged; stacked directly on Project 4 Spiral cycle 391 (#813). No merge to main.
