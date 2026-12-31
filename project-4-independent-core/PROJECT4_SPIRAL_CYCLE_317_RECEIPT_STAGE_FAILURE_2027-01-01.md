# Slobodna Eva — Spiral cycle 317: receipt staging failure and safe retry

## Purpose

Cover the local receipt-publication boundary after a successful remote fetch and successful atomic receipt-file creation, when `git add` returns a command failure.

Cycle 316 covers a failed remote receipt lookup before local file creation. This cycle covers the later staging step and verifies recovery from the intentionally retained untracked receipt file.

## Regression

A temporary local repository and bare remote are initialized. The test creates staged, unstaged, unrelated staged, and untracked user work, then injects a failure on the receipt-specific `git add` command.

The regression verifies:

- the initial fetch succeeds and the receipt file is atomically written;
- the staging failure propagates without commit or push;
- the resulting untracked receipt is the only additional worktree entry;
- HEAD, remote-tracking ref, existing staged/unstaged changes, untracked content, and stash state are preserved;
- a later retry stages and publishes that same receipt exactly once;
- the remote contains exactly one receipt commit and all unrelated local work remains unchanged.

This is distinct from cycle 316 (remote receipt lookup command failure), cycle 309 (lookup timeout), and cycles 310–315 (receipt push/rebase/retry boundaries).

## Scope and safety

Test-only regression using temporary repositories and synthetic receipt data. No production behavior, live activation, Bridge dispatch, scheduler, Chrome/UIA, SQLite, Ollama, stable local runtime, credentials, paid services, or dependencies changed.

## Verification

Require exact-head compilation and the full consumer unit suite on Python 3.10–3.14 and Windows. Keep this PR Draft and unmerged; do not merge to `main`.
