# EVA final research report — 2026-12-23

## Executive conclusion

No short-term BTC/SOL spot strategy has been demonstrated to have positive net expectancy out of sample. No new market backtest, walk-forward experiment, or final holdout was run in this execution. The required market observations were not acquired in a reproducible local dataset, so reporting PnL, sample counts, or strategy rankings would be fabricated.

The earlier uptick/fixed-TP experiments remain exploratory and are not evidence of an edge. The prior BTC results were negative; the marginal SOL TP 1.00% rows had only 9–16 closed trades and ended with open positions. The v1.1 train/test boundary leak and subsequent state-reset concerns remain grounds to exclude those results from proof of profitability.

## Work performed on 2026-12-23

### 1. Current public-data source check

- Rechecked the official Binance Public Data repository. It documents Spot daily/monthly aggTrades archives, the eight-column schema (aggregate ID, price, quantity, first/last trade IDs, timestamp, buyer-maker flag, best-match flag), microsecond timestamps for Spot from 2025-01-01, and adjacent SHA-256 checksum files.
- Rechecked the public Bybit Spot order-book directory listings. The BTC listing currently shows December 2026 files through 2026-12-21 in its rendered tail. The SOL listing also shows late-December entries through 2026-12-21 in the current search result. Directory listings are evidence that filenames are advertised, not proof that ZIP contents download, parse, pass sequence checks, or are complete. No ZIP was downloaded and no checksum was verified in this run.
- Found an additional candidate source, L2WS. Its BTC trade stream page describes a 39-day window (2026-11-13 to 2026-12-21) and fields including exchange timestamp, aggregate trade ID, price, volume, aggressor side, receive timestamp, session epoch and ingest sequence. The service's public pricing page says free access is limited to a one-hour demo (2026-08-18 12:00–13:00 UTC); Starter is $49/month for 30 days; Pro is $149/month for all recorded history (older days prepared on request). Its docs say data and backtests run on the provider's side and results are returned, rather than raw files. This is a plausible research route, but it is a paid/registration-gated service for the recent history and no account, purchase, or API key was created. No L2WS query/backtest was run.
- L2WS status page advertises quality receipts for recent spot days, including 2026-12-14; this is provider-reported status, not independent validation by EVA.

### 2. Source-code audit of current v4

Fetched current default-branch files directly from GitHub:
- `eva_tick_causal_flow_v4.py`, blob SHA `b56c267c6154efe7108eb36d2052c28010d52964`
- `test_eva_tick_causal_flow_v4.py`, blob SHA `3ac6ff9cf985a50db9699bd6569bef74db750c43`
- `EVA_RESEARCH_LOG_2026-12-22_CAUSAL_V4.md`, blob SHA `09a1bf050e0ffe83e3f400cb8c645a9a2ccde1ff`
- `PROJECT2_CONTEXT.md`, blob SHA `65cefd7cdee536588910f6a9bfd80df82fb7359d`

Confirmed in source:
- explicit timestamp unit argument in row parsing;
- finite positive Decimal price and quantity;
- strict boolean buyer-maker parsing;
- timestamp-only exclusive cutoff using `bisect_left`;
- lookback interval `[cutoff-lookback, cutoff)` with explicit latency;
- chronological timestamps and strictly increasing aggregate IDs.

Additional limitations found in the v4 source:
1. `CausalTradeTape` stores `timestamp_unit` as metadata but does not bind or validate that the supplied `Trade.ts_us` values were actually converted according to that unit. The loader/manifest must establish this.
2. `parse_aggtrade_row` accepts seven or more fields and ignores the official eighth `is_best_match` field, as well as the first/last trade IDs. A strict archive validator should require exactly eight columns and validate all schema fields.
3. Aggregate IDs must increase, but continuity/gaps are not checked. A dataset manifest and per-day ID/gap audit are still absent.
4. Symbol and venue are labels supplied by the caller; they are not cryptographically bound to the archive.
5. The module computes a flow feature only. It is not a strategy simulator, does not model positions or fills, and does not implement train/validation, walk-forward, controls, or holdout locking.

The 10/10 synthetic test and py_compile result is recorded in the 2026-12-22 log, but was not re-executed in this 2026-12-23 run. No fresh test-execution claim is made here.

### 3. Historical results and methodology status

| Item | Status |
|---|---|
| Earlier uptick/fixed-TP tests | Exploratory only; not proof of edge |
| v1.1 boundary | Confirmed state leak in prior audit |
| v1.2/v1.3 | Boundary corrections recorded, but no valid independent walk-forward evidence |
| TICK 1.4 | Not a complete backtest harness; prior audit found validation helpers that did not enforce real simulator/holdout isolation |
| v3 | Timestamp-only inclusive cutoff and inferred timestamp-unit limitations |
| v4 | Better causal feature window, but no dataset manifest, strategy simulator or market validation |
| Mean-reversion experiment | Not run |
| Selective aggressive-flow momentum experiment | Not run |
| Time-aligned no-signal/random/buy-hold controls | Not run |
| Walk-forward folds | 0 |
| Untouched final holdout | Not opened |
| Verified market rows in this run | 0 |
| New checksum-verified archives in this run | 0 |
| Net expectancy | Not established |

### 4. Costs and data limitations

The 0.24% round-trip floor remains a research hurdle, not a fully observed execution-cost model. It must include both-side fees, actual historical spread, slippage/latency stress and size/depth impact. aggTrades alone provides neither historical bid/ask nor queue position, displayed depth, cancellation dynamics, or executable fill certainty. Bybit ob200 snapshots or a sequence-valid L2 stream may improve spread/depth reconstruction, but even those do not prove queue priority or actual fills.

### 5. Decision and next gate

No strategy is promoted. Do not tune parameters on a test set or open a final holdout until the data and simulator gates are met.

Required next steps:
1. Acquire BTC and SOL spot trade and L2 data with source manifests, exact coverage, checksum/receipt, sequence and gap validation.
2. Extend v4 ingestion to enforce the complete eight-field Binance schema and bind venue/symbol/date/unit/checksum to each file.
3. Build an event-driven PAPER simulator that starts every fold flat, models both-side fees, spread, latency and pessimistic slippage, and forces explicit time exits.
4. Pre-register rare-event mean-reversion and high-selectivity aggressive-flow momentum hypotheses.
5. Select parameters only on chronological train/validation; run expanding walk-forward with independent flat fold state and time-aligned/no-signal/random/buy-hold controls.
6. Open an untouched final holdout once, only after all design choices are frozen.

## Final conclusion

As of 2026-12-23, EVA has not found convincing reproducible positive out-of-sample net expectancy. The main blocker is not a lack of candidate indicators; it is the absence of acquired, independently validated historical datasets and a complete execution-aware research harness. The honest result is **no proven strategy**.

PAPER/historical only. No real money, trading API keys, or live orders.
