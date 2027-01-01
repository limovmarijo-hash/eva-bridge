# Slobodna Eva — Spiral cycle 323: non-zero receipt diff-probe failure

## Purpose

Cover the distinct failure branch where receipt-specific staging completes, but the subsequent read-only `git diff --cached --quiet` probe returns an unexpected non-zero exit status (neither 0 nor the expected 1).

## Regression

Use a temporary local/bare repository with pre-existing staged, unstaged, and untracked work. Execute the real receipt-specific `git add` and real cached-diff probe, then return a synthetic non-zero probe status.

Verify that:
- the consumer raises the documented `activation_receipt_stage_failed` error;
- no commit or push is attempted during the failed call;
- HEAD and the remote-tracking ref remain unchanged;
- the receipt is staged while unrelated staged/unstaged/untracked work and stash state are preserved;
- retry stages idempotently, commits only the receipt, and pushes exactly once;
- the remote contains the expected receipt and exactly one receipt commit;
- unrelated local index/worktree state is restored exactly.

This is distinct from cycle 321's timeout after completed receipt staging and cycle 322's timeout after the completed diff probe. It exercises the explicit unexpected-return-code branch.

## Scope and safety

Test-only regression using temporary repositories and synthetic receipts. No production behavior, live activation, Bridge dispatch, scheduler, Chrome/UIA, SQLite, Ollama, stable local runtime, credentials, paid services, or dependencies changed.

## Verification

Require exact-head compilation and the full consumer unit suite on Python 3.10–3.14 and Windows. Keep this PR Draft and unmerged; do not merge to main.
