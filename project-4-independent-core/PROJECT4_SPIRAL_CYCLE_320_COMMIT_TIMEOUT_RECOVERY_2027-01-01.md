# Slobodna Eva — Spiral cycle 320: completed receipt commit with timeout

## Purpose

Cover the precise timeout variant of cycle 319. The real receipt-specific Git commit completes, but the caller receives `subprocess.TimeoutExpired` rather than a normal result.

## Regression

Use a temporary local repository and bare remote with pre-existing staged, unstaged, and untracked work. The test double executes the real commit, then raises `subprocess.TimeoutExpired`.

Verify that:
- the receipt commit exists locally and has the original HEAD as its parent;
- no push is attempted during the ambiguous first call;
- the remote-tracking ref remains unchanged;
- staged, unstaged, untracked, and stash state are preserved;
- retry recognizes the existing local receipt commit, creates no duplicate, and pushes exactly once;
- the remote contains the expected receipt event ID;
- all unrelated local work remains intact after publication.

This is deliberately distinct from cycle 319's generic `RuntimeError` acknowledgement failure: it exercises the actual timeout exception emitted by `subprocess.run`.

## Scope and safety

Test-only regression using temporary repositories and synthetic receipts. No production code, live activation, Bridge dispatch, scheduler, Chrome/UIA, SQLite, Ollama, stable local runtime, credentials, paid services, or dependencies changed.

## Verification

Require exact-head compilation and the full consumer unit suite on Python 3.10–3.14 and Windows. Keep this PR Draft and unmerged; do not merge to main.
