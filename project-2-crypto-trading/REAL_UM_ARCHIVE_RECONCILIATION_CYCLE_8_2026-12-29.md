# Project 2 — seven-day real USD-M archive reconciliation (cycle 8)

## Scope
Extend the verified four-day BTCUSDT/SOLUSDT raw-trades versus daily Kline reconciliation to seven consecutive UTC days: 2026-12-16 through 2026-12-22.

## Method
- Download daily raw-trades and 1d Kline ZIP archives for BTCUSDT and SOLUSDT.
- Download and verify each published SHA-256 sidecar before parsing (28 ZIPs and 28 sidecars).
- Run the existing Decimal-based reconciler independently for each of the 14 symbol/day combinations.
- Record status, raw/Kline trade counts, exact base/quote volumes and differences.
- Preserve REVIEW_REQUIRED as a distinct auditable outcome; it is not treated as exact reconciliation.

## Boundaries
Public read-only Binance Vision archives on ephemeral GitHub Actions runners only. No exchange credentials, account access, orders, funds, production strategy changes, paid services, new dependencies or local Lenovo file changes. Project 2 remains historical/PAPER-only. This data-integrity exercise is not evidence of strategy profitability.

## Verification
Pending exact-head GitHub Actions run. Results will be recorded only after inspecting all archive checksums, all 14 reconciliation reports, and every CI job.
