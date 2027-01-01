# Slobodna Eva — Spiral cycle 322: completed receipt diff probe with timeout

## Purpose

Cover the ambiguity immediately after receipt staging: the real read-only `git diff --cached --quiet` probe completes, but the caller receives `subprocess.TimeoutExpired`.

## Regression

Use a temporary local/bare repository with pre-existing staged, unstaged, and untracked work. Execute the actual receipt-specific `git add` and actual cached-diff probe, then inject the timeout after the probe has returned.

Verify that:
- HEAD and the remote-tracking ref remain unchanged after the ambiguous first call;
- no commit or push occurs during that call;
- the receipt is staged while unrelated staged/unstaged/untracked work and stash state are preserved;
- retry stages idempotently, commits only the receipt, and pushes exactly once;
- the remote contains the expected receipt and exactly one receipt commit;
- unrelated local index/worktree state is restored exactly.

This is distinct from cycle 318's non-zero `git add` failure, cycle 320's timeout after a completed commit, and cycle 321's timeout after a completed `git add`.

## Scope and safety

Test-only regression using temporary repositories and synthetic receipts. No production behavior, live activation, Bridge dispatch, scheduler, Chrome/UIA, SQLite, Ollama, stable local runtime, credentials, paid services, or dependencies changed.

## Verification

Require exact-head compilation and the full consumer unit suite on Python 3.10–3.14 and Windows. Keep this PR Draft and unmerged; do not merge to main.
