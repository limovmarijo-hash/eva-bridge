# Project 2 — coverage boundary regressions (cycle 22)

## Finding carried forward

Cycle 21 added the explicit `raw_trade_id_range_coverage_complete` diagnostic dimension. It remains separate from `status` and `review_required`; the 29 BTCUSDT raw rows outside the archived USD-M aggTrade ID ranges remain unclassified.

## Isolated regression coverage

- Assert that a truncated uncovered-row sample never makes the coverage gate appear complete.
- Exercise uncovered raw IDs before the first aggregate range, between aggregate ranges, and after the last aggregate range in one synthetic report.
- Verify the full uncovered count, each bucket count, ordered sample labels, and a false coverage gate.

## Interpretation and boundaries

This is test-only hardening of the diagnostic meaning. It does not infer the trade type or cause of uncovered rows, change reconciliation status, drop rows, or alter the production reconciler. Historical/PAPER-only; no API credentials or calls, live orders, funds, paid services, new dependencies, `main`, or stable runtime changes. Draft only; no merge.
