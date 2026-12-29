# Binance USD-M Futures aggTrades — 2026-12-20 validation

Date recorded: 2026-12-28
Symbols: BTCUSDT, SOLUSDT
Overall daily-Kline reconciliation: `REVIEW_REQUIRED` because BTCUSDT daily totals differ; SOLUSDT is volume-reconciled.

## Acquisition and archive integrity

The initial read-only staging inventory found no 2026-12-20 archive or validation report for either symbol. Both archives were then acquired into the isolated folder `Project2-Data-Staging/2026-12-20/aggTrades`, one symbol per task, without overwriting existing files.

| Symbol | Bytes | Published and actual SHA-256 | Download task |
|---|---:|---|---|
| BTCUSDT | 20,786,756 | `b6dce9bbbaf67900b5db659c8e03a574c3b6348633134a2fa690b39486fd2d65` | `20261228034839000000000000000000` |
| SOLUSDT | 2,890,276 | `624c73dc2c10efc3293f728e1968203baf6a83f42c479ed59d129242a0e597bd` | `20261228035141000000000000000000` |

Both download tasks returned `CHECKSUM_PASS`.

## Structural validation

Validator task: `20261228035333000000000000000000`  
Result: `exit_code=0`, overall `STRUCTURE_PASS`.

| Metric | BTCUSDT | SOLUSDT |
|---|---:|---:|
| ZIP CRC | PASS | PASS |
| Data rows | 1,709,166 | 195,899 |
| agg_trade_id gaps | 0 | 0 |
| agg_trade_id regressions | 0 | 0 |
| Timestamp regressions | 0 | 0 |
| Invalid rows | 0 | 0 |
| Underlying raw trade-ID range gaps | 478 | 159 |
| First UTC timestamp | 00:00:00.003 | 00:00:00.003 |
| Last UTC timestamp | 23:59:59.976 | 23:59:59.848 |
| Total base quantity | 180,768.588 | 18,376,570.26 |
| Total quote notional | 8,413,181,494.0871 USDT | 1,101,809,362.0728 USDT |

Underlying raw trade-ID range gaps are separate from agg_trade_id continuity; they are recorded as diagnostics, not automatically treated as missing aggTrades rows.

## Daily Kline reconciliation

Reconciliation task: `20261228035513000000000000000000`  
Report: `kline_reconciliation_2026-12-20.json`  
The daily Kline archive SHA-256, ZIP CRC, schema and UTC-day bounds all pass for both symbols.

| Metric (daily Kline − aggTrades) | BTCUSDT | SOLUSDT |
|---|---:|---:|
| Base volume | −0.214 BTC | 0 |
| Quote volume | −9,933.51620 USDT | 0 |
| Taker-buy base | 0 | 0 |
| Taker-buy quote | 0 | 0 |
| Kline trade count | 4,220,905 | 1,349,761 |
| Underlying ID range width | 4,221,082 | 1,349,777 |
| Trade count minus ID range width | −177 | −16 |
| Status | `REVIEW_REQUIRED` | `VOLUME_RECONCILED` |

For BTCUSDT the 20 Dec discrepancy is entirely on the seller-side decomposition: total Kline-minus-aggTrades is −0.214 BTC / −9,933.51620 USDT, while taker-buy differences are zero. Do not adjust quantities to force agreement.

## Cross-day observation

When the BTCUSDT daily differences for 2026-12-20 through 2026-12-23 are summed, the differences cancel exactly for all four volume measures:
- base volume: 0.000 BTC;
- quote volume: 0.00000 USDT;
- taker-buy base: 0.000 BTC;
- taker-buy quote: 0.00000 USDT.

This is a strong clue that the daily allocation may differ across adjacent UTC buckets, but it does not prove the cause. Per-minute comparison is required before using BTC intraday flow features or markouts.

## Research boundaries

- Project 2 remains PAPER-only.
- This is archive and reconciliation validation, not a trading signal, backtest, PnL result or profitability claim.
- No live orders, funded activity, paid data or subscriptions.
- aggTrades do not provide historical bid/ask, queue position, executable fills or full L2 order-book events.
