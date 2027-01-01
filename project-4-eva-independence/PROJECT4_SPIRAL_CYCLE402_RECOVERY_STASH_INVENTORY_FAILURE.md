# Slobodna Eva — Spiral cycle 402: post-create recovery-stash inventory failure

## Finding

Cycle 401 verifies that EVA fails closed when its recovery-stash command fails before creating the event-scoped stash. The complementary boundary is a successful stash creation followed by failure to read the post-operation stash inventory. At this point the user's work is safely stored, but EVA cannot prove the identity needed for apply/drop.

## Regression

A synthetic local/bare repository forces the initial receipt push to fail, allows the real event-scoped recovery stash to be created, and then injects a failure in the subsequent `git stash list --format=%H%x09%gs` call.

The consumer must return `activation_receipt_stash_failed` without pull, apply, drop, or another receipt push. The test verifies the exact local receipt, unchanged remote ref, clean worktree after stashing, preservation and contents of the recovery stash, and preservation of both pre-existing stash identities.

## Scope and verification

Test/documentation/CI only; no production recovery logic, live activation, stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, Project 2 behavior, credentials, paid services or new dependencies changed. Dedicated exact-head CI compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. All six jobs must pass on the final head.

Draft/unmerged; stacked directly on Project 4 Spiral cycle 401 (#834). No merge to main.
