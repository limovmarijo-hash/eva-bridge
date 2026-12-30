# Project 2 — cycle 110: fail-closed trade boundary before Bybit replacement snapshots

## Scope

This is a narrow, backward-safe diagnostic increment after cycle 109. It does not yet reinterpret non-reset snapshot update-ID gaps or remove legacy snapshot comparisons. It adds explicit evidence for the interval that cycle 109 identified as uncertain.

## Implementation

- Record every subsequent valid snapshot as a replacement boundary, including the immediately preceding applied event and the new snapshot's `cts`, `u`, and `seq`.
- When the next unapplied book event is a snapshot, classify trades strictly after the last applied event's `cts` and strictly before the snapshot `cts` as having no proven preceding book.
- Exclude those trades from the price/book comparison denominators and add `trades_before_snapshot_replacement` to the report.
- Fail the single-day and multi-day book-integrity gates if this count is nonzero, missing, or not a nonnegative integer (booleans are rejected).
- Preserve the existing snapshot mismatch and update-ID-gap gates. This cycle does not relax them.

## Regression coverage

Offline tests cover a trade in the pre-replacement interval, a trade at/after the replacement boundary, replacement-boundary recording, and a multi-day gate that rejects uncertain trades even if an upstream summary claims success.

## Verification boundary

This cycle is not a profitability test and does not infer a fill. It does not resolve the 2026-12-17 38-ID snapshot boundary. The seven-day price/book audit must remain `REVIEW_REQUIRED` until all daily evidence gates are independently satisfied. No live orders, funds, accounts, credentials, secrets, paid services, new dependencies, or local Lenovo/EVA runtime changes.

Draft/unmerged; stacked on Project 2 cycle 109, not `main`.
