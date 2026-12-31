# Binance USD-M Futures aggTrades — 2026-12-21 validation

Date recorded: 2026-12-28
Branch: `research/project2-data-ingest-2026-12-28`
Symbols: BTCUSDT, SOLUSDT
Status: both archives CHECKSUM_PASS + STRUCTURE_PASS; daily-Kline reconciliation pending.

## Acquisition

Local Bridge downloaded the official daily USD-M Futures aggTrades archives and matched the published SHA-256 sidecars:

| Symbol | Archive bytes | SHA-256 | Download task |
|---|---:|---|---|
| BTCUSDT | 23,378,350 | `8d8a4a4b9c2b05fd939a328f2b0b0d378220faa84fca4d78702404e04b43eb48` | `54b0e96051405aeb94937fee537306a2` |
| SOLUSDT | 3,015,141 | `ee5a9acf3f87e3dfd284f4e454dce778cc408cf9f575e5159b25bad4535b3078` | `02dc18669f2640a3610be43500b52730` |

Both downloads returned exit code 0. No pre-existing project data was overwritten.

## Structural validation

Reusable one-day validator task: `c2a2202a2417410b5e64ef84de3c093d`  
Result: `exit_code=0`, `overall_status=STRUCTURE_PASS`.

The exact seven-column header was:
`agg_trade_id,price,quantity,first_trade_id,last_trade_id,transact_time,is_buyer_maker`.

| Metric | BTCUSDT | SOLUSDT |
|---|---:|---:|
| ZIP CRC | PASS | PASS |
| Data rows | 1,915,911 | 208,905 |
| First agg_trade_id | 3,641,938,656 | 1,124,179,635 |
| Last agg_trade_id | 3,643,854,566 | 1,124,388,539 |
| agg_trade_id gaps | 0 | 0 |
| agg_trade_id regressions | 0 | 0 |
| Timestamp regressions | 0 | 0 |
| Invalid rows | 0 | 0 |
| First UTC timestamp | 00:00:00.077 | 00:00:00.006 |
| Last UTC timestamp | 23:59:59.902 | 23:59:59.856 |
| Full UTC-day coverage | PASS | PASS |
| Underlying raw trade-ID range gaps | 375 | 132 |
| Underlying raw trade-ID range overlaps | 0 | 0 |

Underlying raw trade-ID range gaps are not the same as gaps in aggregate-trade IDs. They are recorded as a separate semantic caveat and must not be silently filled or automatically classified as missing archive rows.

## Descriptive flow totals

| Metric | BTCUSDT | SOLUSDT |
|---|---:|---:|
| Buyer-aggressor rows | 962,595 | 101,942 |
| Seller-aggressor rows | 953,316 | 106,963 |
| Buyer-aggressor base quantity | 114,742.643 | 8,509,029.21 |
| Seller-aggressor base quantity | 119,083.005 | 8,789,547.50 |
| Total base quantity | 233,825.648 | 17,298,576.71 |
| Buyer-aggressor quote notional | 5,196,548,440.6730 USDT | 493,870,379.8312 USDT |
| Seller-aggressor quote notional | 5,392,171,645.2030 USDT | 510,270,983.3148 USDT |
| Total quote notional | 10,588,720,085.8760 USDT | 1,004,141,363.1460 USDT |

Binance's USD-M aggTrades field `is_buyer_maker=false` identifies buyer-aggressor activity; `true` identifies seller-aggressor activity. These are descriptive trade-flow totals only, not a signal, markout, backtest, PnL or profitability claim.

## Kline status and next gate

The seven-day 1m/1d Kline reference set for 2026-12-20–26 is already fully validated: SHA-256, ZIP CRC, exact 12-column USD-M schema, 1,440 contiguous 1m rows per day, and exact 1m-to-1d sums for volume, quote volume, taker-buy base/quote and trade count.

**The 2026-12-21 aggTrades-to-daily-Kline comparison is complete.** Local Bridge task `20261228034743000000000000000000` created `kline_reconciliation_2026-12-21.json` with overall status `REVIEW_REQUIRED`.

| Reconciliation metric | BTCUSDT | SOLUSDT |
|---|---:|---:|
| Daily Kline SHA-256 / ZIP CRC / schema / UTC bounds | PASS | PASS |
| Base-volume difference (aggTrades − Kline) | +0.194 BTC | 0 |
| Quote-volume difference (aggTrades − Kline) | +9,032.98220 USDT | 0 |
| Taker-buy base difference | −0.020 BTC | 0 |
| Taker-buy quote difference | −900.53400 USDT | 0 |
| Kline trade count | 5,039,586 | 1,325,484 |
| Underlying ID range width | 5,039,674 | 1,325,500 |
| Trade count minus ID range width | −88 | −16 |
| Final status | `REVIEW_REQUIRED` | `VOLUME_RECONCILED` |

The Kline files themselves pass integrity and structural checks for both symbols. The BTC volume differences are not to be scaled away or treated as rounding noise without evidence. The ID-range-width difference is a separate diagnostic and is not equivalent to aggTrades row count. Keep BTC excluded from any reconciled flow baseline pending explanation; SOL is volume-reconciled for this date.

## Research boundaries

- This is historical data validation only. Project 2 remains PAPER-only.
- No live orders, funded activity, trading API keys, paid data or external subscriptions were used.
- aggTrades do not provide historical bid/ask, queue position, executable fills or full L2 order-book events.
- Do not infer OFI, microprice, maker-fill probability or profitability from these data.
- The seven-day flow sample is not complete until 2026-12-20 aggTrades are independently checked and all required reconciliation gates are documented.
