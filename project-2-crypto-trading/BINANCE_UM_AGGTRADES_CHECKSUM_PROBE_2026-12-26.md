# Project 2 — Binance USD-M aggTrades checksum and content validation
Date: 2026-12-28 (Europe/Zagreb)  
Branch: `research/project2-data-ingest-2026-12-28`  
Source: official Binance Data Vision daily USD-M Futures aggTrades archives  
UTC data date: 2026-12-26

## Purpose
This is a narrow data-acquisition checkpoint for the existing signed-aggressive-flow research path. It does not change any strategy, model, PAPER setting, or existing data protocol.

## Local acquisition result
The archives and official checksum sidecars were downloaded through the local EVA Bridge to a new, dedicated staging directory under LocalAppData. Existing project files were not overwritten and no market data was committed to GitHub.

| Symbol | Archive bytes | Official SHA-256 | Locally calculated SHA-256 | Checksum |
|---|---:|---|---|---|
| BTCUSDT | 14,968,043 | `15ad900ffb6b22607ac35e236968b95f3340c5ae0b019cfa958f90fc522605c7` | `15ad900ffb6b22607ac35e236968b95f3340c5ae0b019cfa958f90fc522605c7` | PASS |
| SOLUSDT | 2,048,152 | `680add4c11642b1bb714227e4597e499baab4b0af1275f70a9747c018ca8dc73` | `680add4c11642b1bb714227e4597e499baab4b0af1275f70a9747c018ca8dc73` | PASS |

Exact official archive paths:
- `https://data.binance.vision/data/futures/um/daily/aggTrades/BTCUSDT/BTCUSDT-aggTrades-2026-12-26.zip`
- `https://data.binance.vision/data/futures/um/daily/aggTrades/SOLUSDT/SOLUSDT-aggTrades-2026-12-26.zip`

Both local SHA-256 values exactly match their published sidecar values.

## Content validation — final corrected result
The first parser draft incorrectly assumed eight columns; Binance's official Public Data README specifies seven for USD-M Futures. The next draft then failed to skip the CSV header. Both were parser assumptions, not archive defects. The final header-aware seven-column parser completed successfully through the local Bridge.

Final task: `66ca5b581a85be06637f7960cdae0bd4`  
Bridge result: `status=success`, `exit_code=0`, `overall_status=STRUCTURE_PASS`.

The exact header is:
`agg_trade_id,price,quantity,first_trade_id,last_trade_id,transact_time,is_buyer_maker`

| Metric | BTCUSDT | SOLUSDT |
|---|---:|---:|
| ZIP CRC | PASS | PASS |
| CSV data rows | 1,218,245 | 141,934 |
| Column count | 7 throughout | 7 throughout |
| First aggregate ID | 3,653,681,533 | 1,125,288,251 |
| Last aggregate ID | 3,654,899,777 | 1,125,430,184 |
| Aggregate ID gaps | 0 | 0 |
| ID/time regressions | 0 | 0 |
| Timestamp unit | milliseconds | milliseconds |
| First UTC timestamp | 00:00:00.052 | 00:00:00.002 |
| Last UTC timestamp | 23:59:59.791 | 23:59:59.122 |
| First/last within UTC day | PASS | PASS |
| Final structure status | STRUCTURE_PASS | STRUCTURE_PASS |

The official README independently confirms the seven-column USD-M schema and millisecond-style timestamps. Source: `https://github.com/binance/binance-public-data/blob/master/README.md`.

**Interpretation boundary:** this validates ZIP integrity, the observed CSV structure, row count, aggregate ID monotonicity/continuity, and the first/last timestamps within the requested UTC day. It does not yet reconcile the underlying trade-ID ranges, calculate descriptive taker-flow totals, prove every possible data-quality property, or supply L2.

## Descriptive aggressor-flow baseline (single day; not a strategy result)

A read-only streaming summary was computed from the two validated archives. Binance defines `is_buyer_maker=true` as the buyer being maker; therefore the seller is the aggressor. When false, the buyer is the aggressor. The official USD-M aggTrades endpoint also states that insurance-fund and ADL trades are not included in the aggregate-trade response, and RPI orders are aggregated without a special tag.

| Metric | BTCUSDT | SOLUSDT |
|---|---:|---:|
| Aggregate rows | 1,218,245 | 141,934 |
| Buyer-aggressor rows | 611,217 | 67,242 |
| Seller-aggressor rows | 607,028 | 74,692 |
| Buyer-aggressor base quantity | 74,001.936 | 4,966,363.32 |
| Seller-aggressor base quantity | 74,393.773 | 5,330,956.70 |
| Net aggressive base quantity | -391.837 | -364,593.38 |
| Net base imbalance | -0.2640% | -3.5407% |
| Net quote notional | -19,560,530.4969 USDT | -22,053,404.9936 USDT |
| Net quote imbalance | -0.2675% | -3.5613% |

Underlying raw trade-ID ranges represented by the aggregates show 322 gaps for BTCUSDT and 97 for SOLUSDT, with zero overlaps. These are **not automatically classified as missing archive rows**: Binance's official endpoint documentation says insurance-fund and ADL trades are excluded from aggTrades, while RPI orders are aggregated without a special tag. The gaps require reconciliation against a separately documented reference before interpreting them as missing market trades. The aggTrade IDs themselves remain gap-free in both datasets.

These values are a one-day descriptive baseline only. They are not predictive evidence, a signal, a backtest, PnL, or proof of a tradable edge. They do not include fees/slippage or L2 context.

Sources:
- Binance USD-M Futures compressed/aggregate trades documentation: `https://developers.binance.com/docs/derivatives/usds-margined-futures/market-data/rest-api/Compressed-Aggregate-Trades-List`
- Binance Public Data README: `https://github.com/binance/binance-public-data/blob/master/README.md`

## Research restrictions
- These are trade-only aggTrades. They do not establish L2 order-flow imbalance, microprice, queue position, or maker-fill probability.
- No backtest, markout, PnL, or profitability conclusion was run or claimed.
- No live orders, funded activity, trading API keys, or external subscriptions were used.
- Keep Spot and USD-M data formats and timestamp rules separate.
- Do not silently fill ID/time gaps or infer complete coverage from a valid checksum.

## Next gate
1. Reconcile the 322 BTCUSDT and 97 SOLUSDT underlying raw trade-ID gaps against a documented reference; do not assume they are archive omissions.
2. Probe matching 2026-12-26 `bookDepth` archives only as percentage-band data; run coverage and per-band frozen-value tests.
3. Do not describe `bookDepth` as full L2 and do not infer L2 OFI or queue position.
4. Only after these checks decide whether this date is suitable for a small offline PAPER research experiment.
5. Preserve the existing Project 2 code and all PAPER-only guardrails.

**Status:** BTCUSDT and SOLUSDT 2026-12-26 USD-M aggTrades are checksum-verified and have passed corrected ZIP/CSV/aggregate-ID/time structural validation. Descriptive flow metrics are computed; underlying raw trade-ID gaps remain unexplained but are not presumed to be missing market trades. The matching bookDepth quality probe remains pending.