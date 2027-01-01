# Slobodna Eva — Spiral cycle 394: post-apply stash inventory RuntimeError

## Finding
Cycle 362 covers a post-apply stash inventory command rejection before the command completes. Cycle 375 covers TimeoutExpired after the actual inventory completes, and cycle 393 covers OSError after the actual inventory completes. The remaining distinct ambiguous outcome is RuntimeError reported after the real `git stash list --format=%H` has completed.

## Regression
The synthetic local/bare repository performs the actual recovery stash apply and actual post-apply stash inventory, then injects RuntimeError. It verifies the stable `activation_receipt_stash_failed` contract, exact restoration of staged/unstaged/untracked work, preservation of the recovery stash and both pre-existing stash identities, unchanged remote state at the failure boundary, and idempotent retry that publishes the receipt without repeating stash apply or stash inventory.

## Verification gate
Dedicated exact-head CI compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. All six jobs and the cycle-394 regression must pass on the final head.

## Scope and safety
Test-only. Production exception normalization already exists and is unchanged. No live activation, stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, Project 2 behavior, credentials, paid services or new dependencies changed. Draft/unmerged; stacked directly on Project 4 Spiral cycle 393 (#819). No merge to main.
