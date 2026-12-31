# Slobodna Eva — Spiral cycle 292: retain stash when restore fails

## Discover
Cycle 290 verifies successful stash/rebase/restore. Cycle 291 verifies that a failed rebase leaves the recovery stash intact. One adjacent failure path remains: rebase succeeds, but restoring the stash with --index fails.

## Reproduce and verify
Use a temporary local repository and bare remote with staged and untracked user work. Inject a rejected first receipt push, allow the recovery pull/rebase to complete, then inject failure specifically at stash apply. Verify the recovery stash remains and still contains both user changes, the local receipt commit exists, and the remote receipt is absent (not falsely published). The test deliberately does not require a clean worktree after a failed apply, because a failed apply may partially restore files; the stash is the durable recovery copy.

## Spiral safety
Test-only; production code unchanged. Temporary repositories and synthetic receipts only. Exact-head CI compiles and runs the full consumer suite on Python 3.10–3.14 and Windows. No live activation, Bridge dispatch, scheduler, Chrome/UIA, SQLite, Ollama, stable local runtime, credentials, paid services or dependencies changed.

Draft/unmerged; stacked on Project 4 Spiral cycle 291 (#628), not main. No merge to main.
