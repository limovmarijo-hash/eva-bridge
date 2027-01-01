# Slobodna Eva — Spiral cycle 389: completed recovery stash-drop RuntimeError

## Finding

Cycle 376 verifies a recovery `git stash drop` that completes before the command wrapper reports `TimeoutExpired`. The same ambiguous completed-side-effect case was not independently exercised for `RuntimeError`.

## Regression

A synthetic local/bare repository forces the initial receipt push to reject, then allows the recovery stash, pull/rebase and stash apply to complete. The real recovery stash drop then completes before the wrapper raises `RuntimeError`.

The regression verifies:
- the stable `BridgeError("activation_receipt_stash_failed")` contract;
- the exact local receipt remains recoverable and the remote remains unchanged at the failure boundary;
- staged, unstaged and untracked work is restored;
- both pre-existing stash identities and payloads are preserved, with no residual recovery stash;
- retry publishes the exact receipt once without repeating stash, pull, apply or drop operations.

## Verification gate

The exact-head workflow compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. All six jobs and the cycle-389 regression must pass on the final head.

## Scope and safety

Test-only. No production source, live activation, stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, Project 2 behavior, credentials, paid services or new dependencies changed. Draft/unmerged; stacked directly on Project 4 Spiral cycle 388 (#806). No merge to main.
