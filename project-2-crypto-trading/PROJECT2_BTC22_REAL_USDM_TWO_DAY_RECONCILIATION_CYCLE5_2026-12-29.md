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

## Verification — exact code/workflow head

- Code/workflow head: `1672435d2440b983e00416f8ef5d26e893c535bf`.
- PR run [52421909882](https://github.com/limovmarijo-hash/eva-bridge/actions/runs/52421909882): **SUCCESS, 7/7 jobs** — Python 3.10–3.14, Windows path guard and real archive reconciliation.
- All eight archive SHA-256 sidecars verified **OK** before parsing.

### Reconciliation results

All four symbol/day pairs returned `VOLUME_RECONCILED`; raw/Kline trade counts and all four volume totals matched exactly.

| Symbol | UTC day | Raw/Kline trades | Base volume | Quote volume |
|---|---|---:|---:|---:|
| BTCUSDT | 2026-12-21 | 5,039,586 / 5,039,586 | 233825.842 | 10588729118.85820 |
| SOLUSDT | 2026-12-21 | 1,325,484 / 1,325,484 | 17298576.71 | 1004141363.146000 |
| BTCUSDT | 2026-12-22 | 7,618,201 / 7,618,201 | 334560.986 | 15478758137.03020 |
| SOLUSDT | 2026-12-22 | 1,960,073 / 1,960,073 | 23934094.21 | 1405826957.240200 |

For every pair/day, taker-buy base/quote totals also matched exactly; base-volume, quote-volume and trade-count differences were zero.

This is verified two-day/two-symbol archive evidence, not a strategy profitability or live-trading claim. No local Lenovo files were touched.
