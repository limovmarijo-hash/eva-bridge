# Project 2 — three-day real USD-M archive reconciliation, cycle 6

Date: 2026-12-29 (Europe/Zagreb)
Starting point: PR #143 / cycle 5, which verified BTCUSDT and SOLUSDT on 2026-12-21 and 2026-12-22.

## Objective

Extend the real-data integrity check by one additional consecutive UTC day (2026-12-20), retaining both BTCUSDT and SOLUSDT and the existing checksum-before-parse discipline.

## Isolated change

- Download public Binance USD-M Futures daily raw-trades and 1d Kline ZIPs for 2026-12-20, 2026-12-21 and 2026-12-22.
- Download and verify all published SHA-256 sidecars before parsing.
- Reconcile each symbol/day independently using the existing parser.
- Preserve both valid report outcomes, `VOLUME_RECONCILED` and `REVIEW_REQUIRED`; only the former establishes exact volume reconciliation.
- Keep the existing Python 3.10–3.14 matrix and Windows path guard.

## Safety and evidence limits

- USD-M Futures public archives only; no API key, account, paid service, dependency, live order, funds, or production strategy change.
- No changes to `main`; no merge. Project 2 remains historical/PAPER-only.
- Archives are fetched read-only on ephemeral GitHub Actions runners; no local Lenovo files are touched.
- Three-day/two-symbol data integrity is not evidence of strategy profitability or live-trading readiness.

## Verification

Hosted workflow run for the exact final branch head is pending. Record archive checksum and reconciliation results here only after inspecting the completed job output.
