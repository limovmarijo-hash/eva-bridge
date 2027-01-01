# Slobodna Eva — Spiral cycle 382: completed receipt commit RuntimeError

## Finding

Cycle 381 normalizes a nonzero Git commit result before HEAD changes. Cycle 380 proves recovery when a completed commit is followed by `TimeoutExpired`. The newly normalized `RuntimeError` path also needs the completed-operation case: the Git commit can succeed before the shared wrapper reports an error.

## Regression

A synthetic local/bare repository performs the real receipt-only commit and then injects `RuntimeError`. It verifies the exact receipt is already in local HEAD, the remote is unchanged, unrelated staged/unstaged/untracked work and existing stashes are preserved, and retry publishes exactly once without a second commit or stash operation.

## Verification gate

Run compileall and the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. All six exact-head jobs and the cycle-382 regression must pass before marking verified.

## Scope

Test-only; no live activation, stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, credentials, paid services or new dependencies. Draft/unmerged; stacked directly on Project 4 Spiral cycle 381 (#796). No merge to main.
