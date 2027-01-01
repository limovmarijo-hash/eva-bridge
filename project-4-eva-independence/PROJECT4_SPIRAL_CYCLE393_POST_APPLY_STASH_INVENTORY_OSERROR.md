# Slobodna Eva — Spiral cycle 393: post-apply stash inventory OSError

## Finding
Cycle 392 verifies OSError after the actual recovery stash apply completes. A distinct ambiguity remains immediately afterward: the subsequent `git stash list` used to resolve the applied stash identity can complete, then the wrapper can raise OSError. The recovery work is restored, but the consumer must retain the stash and return the stable failure contract rather than guessing whether it can safely drop it.

## Regression
The synthetic local/bare repository performs the actual stash apply and actual post-apply stash listing, then injects OSError. It verifies `activation_receipt_stash_failed`, exact restoration of staged/unstaged/untracked work, preservation of the recovery stash and both prior stash identities, unchanged remote state at the failure boundary, and successful idempotent retry publishing the receipt without repeating stash apply or stash inventory.

## Verification gate
Dedicated exact-head CI compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. All six jobs and the cycle-393 regression must pass on the final head.

## Scope and safety
Test-only. No production source, live activation, stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, Project 2 behavior, credentials, paid services or new dependencies changed. Draft/unmerged; stacked directly on Project 4 Spiral cycle 392 (#817). No merge to main.
