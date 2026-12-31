# Slobodna Eva — Spiral cycle 291: retain recovery stash on failed rebase

## Discovery
Cycle 290 proves successful recovery restores staged, unstaged, and untracked work after a concurrent remote advance. The failure branch also needs a direct regression: if the rebase itself fails after the recovery stash is created, the stash must remain available and no user work may be discarded.

## Smallest change
Add one real temporary local/bare-remote integration test. Stage an unrelated file and create an untracked file, force the initial receipt push to fail, then inject a rebase failure after the consumer creates its recovery stash. Assert the stash still contains both pieces of user work, the worktree is clean because the data is safely stashed, the local receipt commit exists, and the remote receipt was not falsely reported as published.

Production code is unchanged.

## Spiral verification and safety
Discover → reproduce the recovery-failure branch → add a focused regression → run exact-head full consumer tests and compilation on Python 3.10–3.14 plus Windows.

Temporary repositories and synthetic receipts only. No live activation, Bridge dispatch, scheduler, Chrome/UIA, SQLite, Ollama, stable local runtime, credentials, paid services, or dependencies changed. Draft/unmerged; stacked on Spiral cycle 290 (#627), not main.
