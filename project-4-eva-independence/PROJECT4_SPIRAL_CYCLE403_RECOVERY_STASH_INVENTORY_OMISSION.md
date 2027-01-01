# Slobodna Eva — Spiral cycle 403: incomplete post-create recovery-stash inventory

## Finding

Cycle 402 covers a post-create stash inventory command that raises. The adjacent silent-failure boundary is a successful command result whose inventory omits the recovery stash that Git actually created. Treating an incomplete listing as authoritative could leave EVA unable to prove the recovery stash identity.

## Regression

A synthetic local/bare repository forces the initial receipt push to fail, allows EVA's event-scoped recovery stash to be created, and then returns an empty result for the subsequent stash inventory read while leaving the real Git stash untouched.

The consumer must return `activation_receipt_stash_failed` without pull, apply, drop, or another receipt push. The test verifies that the actual recovery stash and both pre-existing stashes remain intact, the worktree is clean, the complete user work is present in the recovery stash, the exact local receipt is preserved, and the remote ref is unchanged.

## Scope and verification

Test/documentation/CI only; no production recovery logic, live activation, stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, Project 2 behavior, credentials, paid services or new dependencies changed. Dedicated exact-head CI compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. All six jobs must pass on the final head.

Draft/unmerged; stacked directly on Project 4 Spiral cycle 402 (#836). No merge to main.
