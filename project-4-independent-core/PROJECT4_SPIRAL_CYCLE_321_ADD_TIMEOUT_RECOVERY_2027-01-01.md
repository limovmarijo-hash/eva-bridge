# Slobodna Eva — Spiral cycle 321: completed receipt staging with timeout

## Purpose

Cover the ambiguous timeout immediately after the receipt-specific `git add` completes. The caller receives `subprocess.TimeoutExpired`, although the receipt has already entered the index.

## Regression

Use temporary local and bare repositories with pre-existing staged, unstaged, and untracked work. The test double executes the real receipt-specific add, then raises the actual timeout exception.

Verify that:
- HEAD and the remote-tracking ref remain unchanged after the ambiguous first call;
- no commit or push is attempted during that call;
- the receipt is staged, while unrelated staged and unstaged work, untracked data, and stash state are preserved;
- retry stages idempotently, commits only the receipt, and pushes exactly once;
- the remote contains exactly one receipt commit and the expected event ID;
- all unrelated local index/worktree state is restored exactly.

This is distinct from cycle 318's non-zero add failure and cycle 320's timeout after a completed commit.

## Scope and safety

Test-only regression using temporary repositories and synthetic receipts. No production code, live activation, Bridge dispatch, scheduler, Chrome/UIA, SQLite, Ollama, stable local runtime, credentials, paid services, or dependencies changed.

## Verification

Require exact-head compilation and the full consumer unit suite on Python 3.10–3.14 and Windows. Keep this PR Draft and unmerged; do not merge to main.
