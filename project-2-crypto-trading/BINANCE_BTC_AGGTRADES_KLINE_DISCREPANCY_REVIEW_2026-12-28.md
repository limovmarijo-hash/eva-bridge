# BTCUSDT aggTrades vs daily Kline — discrepancy review

Date: 2026-12-28
Scope: 2026-12-20 through 23 USD-M Futures
Status: all four daily Kline files pass SHA-256, ZIP CRC, schema and UTC-day checks; BTC daily reconciliation remains REVIEW_REQUIRED on each day. SOLUSDT reconciles on all four dates.

## Sign convention

The existing `reconcile_aggtrades_daily_kline.py` computes:

`difference = daily Kline − aggTrades`

Positive means the Kline total is greater; negative means the aggTrades total is greater. The four fields are base volume, quote volume, taker-buy base and taker-buy quote.

## Observed BTCUSDT differences

| UTC date | Kline − aggTrades base | Kline − aggTrades quote | Taker-buy base difference | Taker-buy quote difference | Seller-side difference* | Status |
|---|---:|---:|---:|---:|---:|---|
| 2026-12-20 | −0.214 BTC | −9,933.51620 USDT | 0 | 0 | −0.214 BTC / −9,933.51620 USDT | REVIEW_REQUIRED |
| 2026-12-21 | +0.194 BTC | +9,032.98220 USDT | −0.020 BTC | −900.53400 USDT | +0.214 BTC / +9,933.51620 USDT | REVIEW_REQUIRED |
| 2026-12-22 | −3.275 BTC | −157,326.025 USDT | same as total | same as total | 0 | REVIEW_REQUIRED |
| 2026-12-23 | +3.295 BTC | +158,226.559 USDT | same as total | same as total | 0 | REVIEW_REQUIRED |

*Seller-side difference is derived as total-volume difference minus taker-buy difference; it is a diagnostic decomposition, not an independent source measurement.

Underlying trade-ID range diagnostics:
- 2026-12-20: Kline trade count 4,220,905; underlying ID-range width 4,221,082; difference −177.
- 2026-12-21: Kline trade count 5,039,586; underlying ID-range width 5,039,674; difference −88.
- 2026-12-22: Kline trade count 7,618,201; underlying ID-range width 7,618,431; difference −230.
- 2026-12-23: Kline trade count 5,565,483; underlying ID-range width 5,565,541; difference −58.

The ID-range width is not aggTrades row count and must not be interpreted as a direct missing-row count.

## What this establishes

1. The 20 Dec and 21 Dec seller-side differences are exactly equal and opposite: −0.214 BTC / −9,933.51620 USDT, then +0.214 BTC / +9,933.51620 USDT.
2. The 21–23 Dec taker-buy differences sum exactly to zero: −0.020 − 3.275 + 3.295 = 0 BTC, with quote differences −900.53400 − 157,326.025 + 158,226.559 = 0 USDT.
3. Across all four days (20–23 Dec), Kline-minus-aggTrades differences sum exactly to zero for total base volume, total quote volume, taker-buy base and taker-buy quote.
4. This exact multi-day cancellation is consistent with a possible difference in daily bucket allocation, but does not prove a timestamp-boundary cause. The sign and aggressor-side patterns vary by date.
5. The daily Kline archives themselves pass their integrity and structure checks; SOLUSDT matches all four volume measures on all four dates.
6. The official aggTrades archives pass their checksum and structural validation. A checksum pass proves the local bytes match the published archive, not that aggTrades and Kline use identical inclusion rules.

No common correction factor, interpolation or quantity scaling is justified. Daily BTC flow buckets for 20–23 Dec remain REVIEW_REQUIRED; cumulative four-day volume conservation is a useful diagnostic, not permission to use unverified intraday buckets.

## Next diagnostic

With the full 2026-12-20–23 archive set now checksum- and structure-validated, an isolated read-only per-minute reconciler and nine unit/end-to-end tests have been added to the research branch. The test suite passed in the authoring environment. Local Bridge task `20261228040105000000000000000000` is queued to re-download the pinned script/tests, verify their Git blob hashes, rerun the tests on the Windows host, then reconcile BTCUSDT 20–23 Dec:
- stream each aggTrades ZIP and bucket rows by UTC minute;
- compare base/quote and buyer-aggressor base/quote totals against the corresponding 1m Kline row;
- report only mismatch minutes, totals and the largest per-minute deltas;
- verify that per-minute deltas sum to the known daily deltas;
- preserve all source ZIPs and existing reports.

This can localize the discrepancy without changing source data. Do not infer the cause until the per-minute comparison and any relevant Binance data-definition checks are complete.

## Project boundaries

Project 2 remains PAPER-only. This review is descriptive data-quality work, not a trading signal, backtest, PnL result or profitability claim. No live orders, funded activity, paid data or subscriptions.
