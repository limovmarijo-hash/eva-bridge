# Slobodna Eva — Spiral cycle 319: ambiguous local receipt commit outcome

## Purpose

Cover a distinct receipt-publication boundary after cycle 318: the Git commit command creates the receipt commit successfully, but the caller observes a non-zero/ambiguous outcome and therefore does not attempt the push.

## Regression

Use a temporary local repository and bare remote with pre-existing staged, unstaged, and untracked work. The test double executes the real receipt-specific commit and then raises the same generic command failure seen by the consumer.

Verify that:
- the receipt commit exists locally and has the original HEAD as its parent;
- no push is attempted in the ambiguous first call;
- the remote-tracking ref remains unchanged;
- unrelated staged, unstaged, untracked, and stash state is preserved;
- retry recognizes the already-committed local receipt, does not create a duplicate commit, and pushes exactly once;
- the remote receipt is byte-meaningfully identified by the expected event ID;
- all unrelated local work remains intact after publication.

This differs from cycle 318, where the commit command fails before creating a commit, and tests the "commit succeeded, acknowledgement failed" boundary.

## Scope and safety

Test-only regression using temporary repositories and synthetic receipts. No production behavior, live activation, Bridge dispatch, scheduler, Chrome/UIA, SQLite, Ollama, stable local runtime, credentials, paid services, or dependencies changed.

## Verification

Require exact-head compilation and the full consumer unit suite on Python 3.10–3.14 and Windows. Keep this PR Draft and unmerged; do not merge to main.
