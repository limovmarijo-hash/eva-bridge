# EVA research log — 2026-12-19: historical spot L2 source discovery and v3 timing contract

## Scope
PAPER/historical only. No live orders, funded activity, trading API keys, or real funds. Re-read the current GitHub Project 2 source and the saved prior research notes before any new conclusion.

## Prior-code audit (source-level, not a new local execution)
Fetched the current public-branch files:
- `eva_tick_quote_flow_v3.py`, blob SHA `b8b684d723dbbb346f08b92f04c04274156ca373`
- `test_eva_tick_quote_flow_v3.py`, blob SHA `06bd1937b5a802b73079e4a73c4f78801990a05e`
- `PROJECT2_CONTEXT.md`, blob SHA `31760a473b80dde8d266af8b4d816e05239a10d9`
- 2026-12-18 audit, blob SHA `7665942a8572d595d8b229d5af7a76695cb7b2ba`

The v3 source confirms:
1. Decimal/positive finite validation is performed by `Trade.__post_init__`, including direct construction.
2. The immutable tape checks nondecreasing timestamps and strictly increasing aggregate IDs at ingestion.
3. `signed_quote_flow` uses binary search and returns rows with timestamps in the inclusive interval [end-lookback, end].
4. Signed quote notional is price × quantity × aggressor sign, not base quantity.
5. The code does not verify archive checksum, completeness, missing IDs, source date/schema contract, or the authenticity of caller-supplied symbol/venue labels.

### Important precision on the same-timestamp concern
A timestamp-only inclusive cutoff is not automatically look-ahead bias if the strategy explicitly makes decisions only after the entire timestamp bucket has arrived and includes a realistic processing/market-data latency. It is unsafe for event-level decisions made between records that share the same timestamp, because the function cannot distinguish those records. The field `decision_after_event_required=True` is descriptive metadata; it does not enforce that execution contract. Classify this as an **un-enforced event-time contract / conditional leakage risk**, not as proof that all v3 calculations leak future data.

### Timestamp normalization
Magnitude-based ms/us normalization is useful but insufficient as provenance validation. Ingestion should assert the source-specific timestamp unit based on exchange, market, and archive date, retain the raw timestamp/unit, and reject implausible date ranges. Do not treat the heuristic alone as archive-schema proof.

### What was not re-executed
This run fetched and reviewed source via the connected GitHub integration. It did not execute the Python files locally and did not rerun the eight unittest methods. Prior reported 8/8 remains a previous-run claim, not a fresh verification today.

## New concrete data-source finding
A live directory listing of the Bybit public historical spot order-book archive was opened for both:
- `https://quote-saver.bycsi.com/orderbook/spot/BTCUSDT/`
- `https://quote-saver.bycsi.com/orderbook/spot/SOLUSDT/`

Both listings expose daily `*_ob200.data.zip` archives beginning 2025-04-29 and continuing through 2026-12-17 in the currently returned listing. The listings contain visible gaps; do not assume uninterrupted daily coverage. The archive path establishes a credible route to historical spot L2 snapshots/updates for both symbols, rather than relying only on trade-price or aggTrades data.

The directory listing is evidence that filenames are published, not evidence that the files have been downloaded, are complete, parse correctly, or are synchronized with the trade archive. The attempted direct file retrieval through this runtime did not yield file bytes. No ZIP was downloaded, no checksum verified, and no row count or sequence coverage measured.

Bybit's official public-trades documentation states that archived historical trades can be downloaded and identifies execution ID, symbol, price, size, taker side, and time in the recent-trade schema: https://bybit-exchange.github.io/docs/v5/market/recent-trade
A current technical description of Bybit's public archive identifies daily spot trade CSV.GZ and spot order-book ZIP paths; use this only as corroboration of paths, not as the primary authority: https://www.manifoldbt.com/guide/free-crypto-tick-data

## Research consequence / preferred next experiment
The previous repeated statement that historical synchronized spot L2 data was simply unavailable should be refined: a plausible public Bybit source path has now been identified for BTCUSDT and SOLUSDT, with visible daily L2 files through 2026-12-17. The remaining block is actual acquisition, checksum/manifest validation, and synchronization—not source discovery.

Priority acquisition protocol:
1. Fetch a short matched date range for BTCUSDT and SOLUSDT spot trades plus `ob200` order-book files from the same Bybit venue and UTC dates.
2. Record exact URLs, byte sizes, SHA-256, archive member names, row/message counts, first/last timestamps, trade IDs, sequence IDs, duplicate counts, missing dates, and parser/schema versions.
3. Establish clock semantics and the order-book archive's snapshot/delta recovery rules before reconstructing a book. If the archive only supports periodic snapshots, label it snapshot-based and do not claim a fully event-reconstructed book.
4. Join trades and book state causally with an explicit conservative latency; never use a book event whose exchange timestamp is later than the decision.
5. Pre-register rare-event mean-reversion and selective aggressive-flow/volatility momentum. Compare each to time-matched no-signal observations, randomized entries matched by time/regime, and buy/hold.
6. Select thresholds only on chronological train/validation folds; use expanding walk-forward with independent flat account state and forced closure of every trade before each fold boundary. Lock the final holdout until the full procedure is frozen and open it once.
7. Model entry/exit fees, spread-crossing, latency and slippage stress. aggTrades alone has no bid/ask, queue, or fillability. Even 100-ms L2 snapshots do not reveal queue position or guarantee executable fills.

## Results
- Historical market files downloaded: 0
- Checksum-verified files: 0
- BTC/SOL sample rows: 0
- Markout/backtest trades: 0
- Train/test or walk-forward PnL: not run
- Net positive expectancy: not established

## Decision
No strategy is promoted. Old uptick/fixed-TP results remain invalid as proof of edge. The new finding is a verifiable route to public Bybit spot L2 archives and a more precise classification of v3's same-timestamp risk. Continue PAPER/historical only.
