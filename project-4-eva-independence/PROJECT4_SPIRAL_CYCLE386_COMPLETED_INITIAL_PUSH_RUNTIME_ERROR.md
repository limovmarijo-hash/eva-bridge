# Slobodna Eva — Spiral cycle 386: completed initial receipt-push RuntimeError

## Finding

The source audit after cycle 385 found an untested ambiguous outcome at the initial receipt push. Cycle 378 covers a push that completes before the wrapper raises TimeoutExpired. The initial push catches RuntimeError separately and enters the concurrent-update recovery path, but no synthetic regression proved that this path remains safe when the push already succeeded and the wrapper then reports RuntimeError.

## Regression

A synthetic local/bare repository performs the real initial receipt push and then injects RuntimeError. The test begins with two unrelated pre-existing stashes plus unrelated staged, unstaged and untracked work.

It verifies:
- the already-published remote receipt remains exact;
- the recovery path preserves and restores all unrelated work and both pre-existing stash identities;
- only the new recovery stash is applied and dropped;
- the recovery push does not create a duplicate commit (remote history remains baseline plus one receipt commit);
- a subsequent retry detects the exact remote receipt and performs no additional push or stash operation.

This test covers the existing RuntimeError recovery behavior; production source is unchanged.

## Verification gate

The exact-head workflow compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. All six jobs and the cycle-386 regression must pass on the final head.

## Scope and safety

Test-only. No live activation, stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, Project 2 behavior, credentials, paid services or new dependencies changed. Draft/unmerged; stacked directly on Project 4 Spiral cycle 385 (#802). No merge to main.
