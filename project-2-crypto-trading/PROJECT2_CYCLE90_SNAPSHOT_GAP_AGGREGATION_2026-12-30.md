# Project 2 — cycle 90: preserve snapshot update-ID gap diagnostics in multi-day aggregates

## Finding

Cycle 88 added per-day order-book counters for non-reset snapshot update-ID discontinuities. The multi-day aggregation layer summed message and snapshot totals but did not propagate the new discontinuity counters into pooled or per-day aggregate summaries. The raw per-day audit retained them, but the aggregate views omitted them.

## Isolated correction

- Add pooled totals for `snapshot_update_id_gap_events` and `snapshot_update_ids_skipped`.
- Sum both counters from each day's order-book audit without changing any replay, comparison, or pass/fail behavior.
- Add deterministic coverage for pooled totals and independent daily totals.
- Preserve `REVIEW_REQUIRED` semantics; these counters remain descriptive evidence, not a mismatch waiver.

## Verification boundary

Both modified files were fetched back from the new branch and checked for the exact aggregation and regression assertions. Hosted Python and Windows CI is pending. No new archive download is required for this deterministic aggregation test.

No strategy changes, live trading, credentials, accounts, orders, funds, secrets, paid services, new dependencies, or local Lenovo/EVA runtime changes. Draft/unmerged; stacked on Project 2 cycle 89, not `main`.