# Binance USD-M aggTrades — 2026-12-23 validation and Kline discrepancy
Date recorded: 2026-12-28  
Symbols: BTCUSDT, SOLUSDT  
Bridge structural validation task: 114b89940f656310f55444df0aeaa33c  
Bridge Kline reconciliation task: 6a3eba1967e79a1f6d3b659171803dcc

## Structural validation

Both official daily aggTrades archives passed published SHA-256, ZIP CRC, seven-column header, positive price/quantity, maker-flag, aggregate-ID continuity, timestamp monotonicity and UTC-day checks. Both have zero invalid rows.

| Symbol | ZIP bytes | SHA-256 | CSV rows | aggTrade-ID gaps/regressions | Timestamp regressions | Underlying ID gaps | Underlying overlaps |
|---|---:|---|---:|---:|---:|---:|---:|
| BTCUSDT | 25,762,063 | 4c23856c2cd73c5caeb3f2d51f1ab3a075bba678a4bbf8803faa41641c96abe6 | 2,125,824 | 0 / 0 | 0 | 355 | 0 |
| SOLUSDT | 3,160,165 | 780c4857e63fe3ce23cd72447a4e47409fbe785c33e4fb0177a02aff936811d6 | 214,360 | 0 / 0 | 0 | 98 | 0 |

## Descriptive flow totals

| Symbol | Buyer-aggressor base qty | Seller-aggressor base qty | Total base qty | Buyer-aggressor quote notional | Seller-aggressor quote notional |
|---|---:|---:|---:|---:|---:|
| BTCUSDT | 118,122.144 | 117,728.242 | 235,850.386 | 5,554,647,803.7331 | 5,535,562,810.5340 |
| SOLUSDT | 9,110,090.05 | 9,442,708.62 | 18,552,798.67 | 536,606,954.7628 | 556,266,342.2091 |

These are descriptive trade-flow totals only, not predictive or profitability evidence.

## Daily Kline cross-check

The independent 1d Kline archives passed SHA-256, ZIP CRC, USD-M header and UTC-day checks. The seven-day 1m Kline validation independently confirms the 1m sums equal the 1d Kline totals.

- SOLUSDT: base volume, quote volume, taker-buy base and taker-buy quote all match aggTrades exactly.
- BTCUSDT: aggTrades is lower than daily Kline by 3.295 BTC and 158,226.559 USDT quote notional. The taker-buy base and quote differences are the same amounts; seller-aggressor totals therefore match. Kline trade count is 5,565,483, versus aggTrades underlying trade-ID range-width sum 5,565,541 (difference -58).

Status: BTCUSDT = STRUCTURE_PASS / KLINE_REVIEW_REQUIRED. SOLUSDT = STRUCTURE_PASS / VOLUME_RECONCILED. Do not alter or scale the aggTrades quantities to force a match.

## Source-scope caveat

Binance's USD-M Compressed Aggregate Trades documentation states that the endpoint returns aggregated market trades and excludes insurance-fund and ADL trades. The documentation also describes the newer normal-quantity field for distinguishing RPI-related quantity. This establishes that aggTrades and other market-data products can have different inclusion semantics; it does not prove that the 3.295 BTC discrepancy on this specific date is caused by those exclusions.

Binance Public Data has also published unresolved issue reports documenting discrepancies between USD-M Kline archives, REST Klines and raw/aggregate trade archives for other dates (for example issue #523). Those reports are context, not proof about this 2026-12-23 sample.

References:
- https://developers.binance.com/docs/derivatives/usds-margined-futures/market-data/rest-api/Compressed-Aggregate-Trades-List
- https://github.com/binance/binance-public-data/issues/523

## Decision and next step

Keep the BTCUSDT 2026-12-23 file as structurally valid but do not include it in a volume-reconciled BTC flow baseline until the discrepancy is explained or explicitly treated as a source-scope limitation. SOLUSDT 2026-12-23 can be retained as volume-reconciled. Continue acquiring earlier days one at a time; apply the same checks and classify discrepancies without silently repairing data.

No strategy, PAPER configuration, live trading, or main branch was changed.
