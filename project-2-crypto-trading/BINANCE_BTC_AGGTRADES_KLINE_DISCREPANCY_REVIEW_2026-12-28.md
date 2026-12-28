# BTCUSDT aggTrades vs daily Kline — discrepancy review

Date: 2026-12-28
Scope: 2026-12-21, 22 and 23 USD-M Futures
Status: all three daily Kline files pass SHA-256, ZIP CRC, schema and UTC-day checks; BTC volume reconciliation remains REVIEW_REQUIRED. SOLUSDT reconciles on all three dates.

## Sign convention

The existing `reconcile_aggtrades_daily_kline.py` computes:

`difference = daily Kline − aggTrades`

Positive means the Kline total is greater; negative means the aggTrades total is greater. The four fields are base volume, quote volume, taker-buy base and taker-buy quote.

## Observed BTCUSDT differences

| UTC date | Kline − aggTrades base | Kline − aggTrades quote | Taker-buy base difference | Taker-buy quote difference | Seller-side difference* | Status |
|---|---:|---:|---:|---:|---:|---|
| 2026-12-21 | +0.194 BTC | +9,032.98220 USDT | −0.020 BTC | −900.53400 USDT | +0.214 BTC / +9,933.51620 USDT | REVIEW_REQUIRED |
| 2026-12-22 | −3.275 BTC | −157,326.025 USDT | same as total | same as total | 0 | REVIEW_REQUIRED |
| 2026-12-23 | +3.295 BTC | +158,226.559 USDT | same as total | same as total | 0 | REVIEW_REQUIRED |

*Seller-side difference is derived as total-volume difference minus taker-buy difference; it is a diagnostic decomposition, not an independent source measurement.

Underlying trade-ID range diagnostics:
- 2026-12-21: Kline trade count 5,039,586; underlying ID-range width 5,039,674; difference −88.
- 2026-12-22: Kline trade count 7,618,201; underlying ID-range width 7,618,431; difference −230.
- 2026-12-23: Kline trade count 5,565,483; underlying ID-range width 5,565,541; difference −58.

The ID-range width is not aggTrades row count and must not be interpreted as a direct missing-row count.

## What this establishes

1. The mismatch is not a simple constant offset: 21 Dec differs in both buyer- and seller-aggressor components; 22 and 23 Dec differences are entirely in the taker-buy component while seller-side totals match.
2. The sign reverses between 22 and 23 Dec.
3. The daily Kline archives themselves pass their integrity and structure checks.
4. SOLUSDT matches all four volume measures on these dates.
5. The official aggTrades archives pass their checksum and structural validation. A checksum pass proves the local bytes match the published archive, not that aggTrades and Kline use identical inclusion rules.

No common correction factor, interpolation or quantity scaling is justified. Keep BTC 21–23 Dec out of any volume-reconciled BTC flow baseline until the cause is understood.

## Next diagnostic

After the missing 2026-12-20 archives are acquired and validated, build an isolated, read-only per-minute reconciliation for BTCUSDT 21–23 Dec:
- stream each aggTrades ZIP and bucket rows by UTC minute;
- compare base/quote and buyer-aggressor base/quote totals against the corresponding 1m Kline row;
- report only mismatch minutes, totals and the largest per-minute deltas;
- verify that per-minute deltas sum to the known daily deltas;
- preserve all source ZIPs and existing reports.

This can localize the discrepancy without changing source data. Do not infer the cause until the per-minute comparison and any relevant Binance data-definition checks are complete.

## Project boundaries

Project 2 remains PAPER-only. This review is descriptive data-quality work, not a trading signal, backtest, PnL result or profitability claim. No live orders, funded activity, paid data or subscriptions.
