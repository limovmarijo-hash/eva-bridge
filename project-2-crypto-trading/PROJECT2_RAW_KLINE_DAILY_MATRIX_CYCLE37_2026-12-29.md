# Project 2 — cycle 37: daily raw-trades versus Kline inclusion control

Date: 2026-12-29  
Scope: BTCUSDT 2026-12-20–23 and SOLUSDT 2026-12-20 USD-M Futures daily archives.

## Why this is the next diagnostic

Cycles 33–36 reconstructed four boundary groups and showed exact adjacent-minute Kline-minus-aggTrades transfers. The earlier review also noted a separate unresolved source-definition question: aggTrades and Klines may differ in trade inclusion (including the current REST \`nq\` field/RPI caveat). Selected raw minutes matched Klines, but that is not a full daily inclusion check.

## Isolated question

Do the official daily raw-trades archives reconcile exactly with the corresponding daily Kline archives for all four BTC dates and the SOL control date, across base, quote, taker-buy base, taker-buy quote and trade count?

## Audit

- Download only the five required raw-trades and five daily Kline archives with official SHA-256 sidecars.
- Verify every sidecar and ZIP CRC before parsing.
- Reuse the existing strict \`reconcile_raw_trades_daily_kline.reconcile\` function; no new parsing or volume formula.
- Produce one consolidated JSON report with each date/symbol result and all exact differences.
- Preserve \`REVIEW_REQUIRED\` as a valid report if any daily pair differs; archive/checksum/schema errors fail closed.

## Interpretation

If all five raw-trades/Kline pairs reconcile, that supports the view that the tested daily totals are aligned and the observed aggTrades residuals are a separate aggregation/bucketing issue. If any pair differs, the report identifies the exact fields and prevents an aggTrades-only conclusion. This is a data-quality control, not a trading signal.

Historical/PAPER-only. No strategy changes, interpolation, live trading, credentials, exchange account, paid service, new dependency, secret or local Lenovo change. Draft only; no merge to \`main\`.
