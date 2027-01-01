# Slobodna Eva — Spiral cycle 397: completed recovery-pull OSError

## Finding

The recovery `git pull --rebase` boundary normalizes `OSError`, `RuntimeError` and `subprocess.TimeoutExpired`. Cycle 364 covers rejection before the pull side effect; cycle 373 covers a completed pull followed by `TimeoutExpired`; cycle 387 covers a completed pull followed by `RuntimeError`. The completed-pull `OSError` outcome remains a distinct untested ambiguous-side-effect case.

## Regression

A synthetic local/bare repository forces the initial receipt push to reject, causing the existing recovery path to create a recovery stash. The real recovery pull/rebase then completes; only afterward does the wrapper raise `OSError`.

The regression verifies the stable `activation_receipt_refresh_failed` contract, unchanged remote state at the failure boundary, a locally recoverable receipt, preservation of staged/unstaged/untracked work in the exact recovery stash, preservation of both pre-existing stash identities, and successful idempotent retry that publishes the exact receipt without repeating the completed pull.

## Verification gate

Dedicated exact-head CI compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. All six jobs and the cycle-397 regression must pass on the final head.

## Scope and safety

Test-only; production exception normalization is already present and unchanged. No live activation, stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, Project 2 behavior, credentials, paid services or new dependencies changed. Draft/unmerged; stacked directly on Project 4 Spiral cycle 396 (#827). No merge to main.
