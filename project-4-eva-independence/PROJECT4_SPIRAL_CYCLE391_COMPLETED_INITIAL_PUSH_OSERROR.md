# Slobodna Eva — Spiral cycle 391: completed initial receipt-push OSError

## Finding

Cycle 378 covers a completed initial receipt push followed by TimeoutExpired; cycle 386 covers the distinct RuntimeError recovery path. The initial push's OSError branch has no dedicated regression for the ambiguous case where Git completed the remote push before the wrapper raised OSError.

## Regression

A synthetic local/bare repository performs the real initial receipt push, then injects OSError. The test verifies the stable activation_receipt_push_failed contract, exact remote receipt publication, preservation of staged/unstaged/untracked work and two pre-existing stash identities, and idempotent retry that detects the published receipt without another push or stash operation.

Test-only; production source and recovery semantics are unchanged.

## Verification gate

The exact-head workflow compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. All six jobs and the cycle-391 regression must pass on the final head.

## Scope and safety

No live activation, stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, Project 2 behavior, credentials, paid services or new dependencies changed. Draft/unmerged; stacked directly on Project 4 Spiral cycle 390 (#810). No merge to main.
