# Project 4 Spiral cycle 297 — multiple pre-existing stashes survive cleanup failure

Date: 2026-12-31

## Purpose
Extend cycle 296's successful retry case and cycle 294's cleanup-failure case into one focused regression: when receipt retry creates a temporary recovery stash while two unrelated stashes already exist, and cleanup of the temporary stash fails, both pre-existing stash identities and their order must remain intact.

## Assertions
- Two pre-existing stash object IDs remain exactly unchanged and in their original order.
- Both pre-existing stash payloads remain readable and retain their relative order beneath the recovery stash, which remains available when cleanup is injected to fail.
- Staged addition and untracked work are restored to the worktree.
- The receipt commit exists locally, but the remote branch does not falsely contain the receipt.
- The injected cleanup failure is surfaced rather than reported as success. The regression checks newline-preserving worktree state on all supported runners.

## Scope and safety
Test-only change. No production code, activation flow, Bridge dispatch, scheduler, Chrome/UIA, SQLite, Ollama, stable local runtime, credentials, paid services, or dependencies changed. Uses temporary repositories and synthetic receipts only.

## Verification
Exact-head GitHub Actions: Python 3.10–3.14 and Windows.
