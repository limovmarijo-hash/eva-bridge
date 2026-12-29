# Project 2 — two-day real USD-M archive reconciliation, cycle 5

Date: 2026-12-29 (Europe/Zagreb)
Starting point: PR #141 / cycle 4, which verified BTCUSDT and SOLUSDT on 2026-12-22.

## Independent finding

Cycle 4 established that the parser accepts the actual public Binance USD-M Futures archives and reconciles one UTC day for BTCUSDT and SOLUSDT. One day is a useful smoke test but does not check adjacent daily archive boundaries or repeatability across consecutive days.

## Isolated change

- Extend the existing read-only GitHub Actions job to 2026-12-21 and 2026-12-22 for BTCUSDT and SOLUSDT.
- Download daily raw-trades and 1d Kline ZIPs plus each published SHA-256 sidecar.
- Verify every archive checksum before parsing.
- Run the existing reconciler separately for all four symbol/day pairs and print counts, totals, differences and report status.
- Keep `VOLUME_RECONCILED` and `REVIEW_REQUIRED` as valid parser outcomes; only the former proves exact reconciliation for that pair/day.
- No production parser, strategy, execution, account, API credential, paid service or dependency change.

## Evidence boundaries

- USD-M Futures only; no Spot timestamp-unit assumptions.
- Public archives are downloaded read-only to ephemeral GitHub Actions runners.
- This is a two-day/two-symbol data-integrity check, not a strategy profitability or trading-readiness claim.
- No changes to `main`; no merge. Project 2 remains historical/PAPER-only.

## Verification

Pending exact-head GitHub Actions run. Record each of the four pair/day statuses and the checksum results here after the hosted workflow completes.
