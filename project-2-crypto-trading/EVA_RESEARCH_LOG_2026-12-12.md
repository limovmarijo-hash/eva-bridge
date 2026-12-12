# EVA Crypto Research Log — 2026-12-12

## Objective
PAPER-only strategy discovery. No live orders, funded accounts, API secrets, or spending. Strategy discovery remains primary.

## Prior-artifact audit
Read the latest GitHub Project 2 context and the complete 2026-12-11 log, then inspected:
- `eva_bybit_book_replay_guard_v6.py`
- `eva_binance_quote_flow_features_v1.py`
- current Project 2 file listing and prior Library research notes (2026-12-02 through 2026-12-06).

Confirmed status:
1. v6 is only a subclass patch over v5; it is not standalone and inherits v5's 50-level bounded-depth semantics and floating-point price keys.
2. v6 tests remain authored but were not executed in the latest recorded run. Do not report them as passing.
3. Binance quote-flow v1 parses strict buyer-maker booleans and calculates signed quote notional, but it has not been validated against downloaded archive rows. Its event-time window is inclusive; any signal decision must occur after the last included event has become observable.
4. TICK 1.0/1.1 positive rows remain invalid as strategy evidence (short holdout, parameter/target sweep, open positions at end, no executable spread/queue/latency model). 1.1 has a confirmed train/test previous-price leak. Later boundary fixes do not rehabilitate old performance rows. TICK 1.4 is a helper layer, not a full replay/backtest.
5. MICRO MOVEMENT remains a collector, not validated historical causal strategy. KYOpion/copy observations and leaderboard ROI are not verified transferable edge.

## New concrete data-access breakthrough (reconnaissance, not yet live-verified)
Reviewed the archived GitHub investigation `Martingale42/archive-collector`, document dated 2026-04-30:
https://github.com/Martingale42/archive-collector/blob/main/docs/recon/2026-04-30-bybit-history-data-api-discovery.md

It documents a public Bybit historical-data download API behind the website UI:
- `GET https://www.bybit.com/x-api/quote/public/support/download/list-products`
- `GET https://www.bybit.com/x-api/quote/public/support/download/list-options?bizType=contract&productId=orderbook`
- `GET https://www.bybit.com/x-api/quote/public/support/download/list-files`

The recorded `list-files` parameter construction is:
- `bizType` (e.g. `contract`)
- `productId` (e.g. `orderbook` or `trade`)
- `symbols` (plural; singular `symbol` reportedly silently returns an empty list)
- `interval=daily`
- `periods` (ignored for orderbook; `1m` for K-lines)
- `startDay`, `endDay` formatted `YYYY-MM-DD` for daily data.

The investigation reports public trade archives as CSV.GZ on `public.bybit.com` and order-book archives as ZIP/deflate JSONL on `quote-saver.bycsi.com`. It demonstrates a historical orderbook archive containing standard V5 WebSocket-shaped snapshot and delta records, e.g. `orderbook.500.BTCUSDT`. It also records a Range-request/partial-decompression procedure before downloading a large archive.

Important provenance qualification: this is a third-party reverse-engineering report in an archived repository, not current official Bybit API documentation. The endpoints and parameters have NOT been called or verified in this run. Treat this as a concrete retrieval lead, not verified availability or data quality. The prior DNS failure may have been specific to the earlier runtime; no inference is made that the current endpoints are reachable.

### Next retrieval protocol
When an environment with network access is available:
1. Call `list-products` and `list-options` anonymously; save raw JSON and UTC retrieval timestamp.
2. Query `list-files` for a single small known-good day and one symbol first (BTCUSDT linear orderbook and trades; then SOLUSDT).
3. Confirm returned file URL, status, content length, Range support and content type.
4. Range-fetch the ZIP header and one deflate stream; verify magic bytes and JSONL schema before full download.
5. Save exact URL, response headers, bytes, SHA-256, archive CRC, raw schema, UTC min/max, row count, duplicate IDs, sequence/time regressions and missing intervals.
6. Match trades and book records by matching-engine timestamps/sequence where available. If no exact synchronization can be established, downgrade to trade-only markout or snapshot-only analysis; do not combine unsynchronized files as if they were causal L2.
7. Test integer tick-price representation before accepting v5/v6 float-key book state.

## New research track: cross-venue funding dislocation
Reviewed Zhivkov, Todorov and Georgiev, “Temporal Dynamics of Market Microstructure in Cryptocurrency Perpetual Futures: Econometric Evidence from Centralized and Decentralized Exchanges,” International Journal of Financial Studies 14(5), 103, published 2026-04-23:
https://doi.org/10.3390/ijfs14050103

The paper reports 9.1 million hourly funding-rate observations across 26 exchanges and 812 symbols over 2025-11-14 to 2026-01-13, with 53 overlapping seven-day windows. It defines cross-venue funding-rate spread as max minus min 8-hour-normalized funding rate for each symbol-hour. Of 994,088 retained symbol-hour spread observations, 18.7% exceeded its 20 bp “high-arbitrage” threshold. The authors describe 20 bp as an approximate institutional round-trip cost floor incorporating maker fees, funding timing uncertainty and slippage. It also reports venue lead/lag relationships in funding rates and significant intraday patterns around settlement timing.

Interpretation:
- Verified paper result: funding-rate dislocations and venue-level information flow are measurable and time-varying in the stated sample.
- Plausible inference: a funding-capture candidate should be screened by expected funding differential net of both-leg fees, bid/ask crossing, basis convergence/divergence risk, margin/capital constraints, settlement eligibility and transfer/hedge constraints.
- Not established: 18.7% of observations were executable profitable trades; 20 bp is not an EVA universal cost threshold; Granger causality in hourly funding rates is not an executable price lead/lag; paper's two-month sample is insufficient for a long-run profitability claim.

### New hypothesis F1 (separate from H1/M1)
At scheduled funding events, when the forecast/realized 8h-normalized funding differential between two venues is large enough to exceed a conservative all-in entry/exit cost and risk buffer, hold a delta-neutral long-perp/short-perp pair across venues through the funding timestamp, then exit under a predeclared time/markout rule.

Falsification design:
- BTCUSDT and SOLUSDT only initially; CEX pairs with reliable public funding history and synchronized executable bid/ask data.
- Signal uses only funding forecasts observable before order placement; never substitute realized funding known only at/after settlement.
- Calculate actual signed funding cashflows for both legs and mark-to-market PnL separately.
- Charge both entry and exit fees, spread, slippage, latency, legging risk, borrow/financing if applicable, and conservative liquidation/margin stress.
- Compare to no-trade and single-venue funding baselines.
- Walk-forward by funding event; hold out entire later calendar blocks and venues. Cluster uncertainty by event/day, not each symbol-hour as independent.
- Reject if apparent carry is offset by basis movement, execution costs, funding forecast error or inability to short/hedge at required size.

## Run outcome and limitations
Completed source review and identified a concrete Bybit public archive API route plus a separate evidence-based funding-dislocation hypothesis. No API endpoint was successfully called; no archive was downloaded; no market dataset, conditional markout, backtest, walk-forward, holdout or PnL was computed. No strategy has passed net-of-costs OOS and forward PAPER validation. No profitability claim.


## Additional audit performed in this execution (2026-12-12 08:45 Europe/Zagreb)

Fetched and inspected the exact committed v5/v6 source and v6 test files from GitHub:
- v5 blob SHA: `661d6fd24019dfcd0b42f1b1d7dd0cf94fe30d8a`
- v6 blob SHA: `46bd95643827f3af2c379dcd604985aa8af03227`
- v6 test blob SHA: `1bb5386c6edd22cf6b61c9fc6aad1d35954fa608`

### New critical replay-integrity defect
The v5 `BybitStandardBook` does not bind an instance to a symbol or depth/topic:
- `data.s` is never read or validated;
- `event.topic` is never read or validated.

A single book instance can therefore accept a BTCUSDT snapshot and then a SOLUSDT delta, or mix messages from different depth topics for the same symbol. Sequence checks do not prove instrument/feed identity. This can silently corrupt reconstructed depth and every downstream OFI, microprice, spread or liquidity feature.

Required correction before any L2 result is trusted:
1. Bind each instance to one exact symbol and one exact topic/depth (or require explicit constructor configuration).
2. Reject missing or mismatched symbol/topic before any mutation and quarantine the instance.
3. Add adversarial tests: cross-symbol snapshot/delta, wrong depth topic, missing symbol, and correct snapshot recovery.
4. Include the symbol/depth identity in every replay artifact and feature row.

### Official protocol cross-check
Opened the official Bybit standard order-book documentation:
https://bybit-exchange.github.io/docs/v5/websocket/public/orderbook

It confirms Spot depths 1/50/200/1000 with documented push intervals 10/20/100/200 ms; snapshots replace local state; delta size zero deletes a level; u=1 denotes a restart snapshot; seq compares timing across depth feeds; cts is matching-engine time and correlates with public trade T; standard stream excludes RPI orders.

Also rechecked the separate full-depth protocol:
https://bybit-exchange.github.io/docs/v5/websocket/public/full-ob

Full-depth is delta-only and requires REST snapshot/buffer bootstrap, consecutive u handling, and reset/re-sync logic. Do not apply those continuity rules blindly to the standard snapshot/delta channel.

### Execution status
Attempted to retrieve raw source from raw.githubusercontent.com in the container; DNS resolution failed. The Bybit CSV.GZ object also remained inaccessible through the web retrieval layer. v6 tests were not run in this execution. No new code patch, market-data download, replay, backtest, walk-forward, holdout or PnL is claimed.

### Decision
Do not use any existing v5/v6-derived order-book feature or strategy result until symbol + depth/topic binding is implemented and tested. Keep prior TICK fixed-TP results excluded as evidence of edge. The next valid market step remains obtaining and checksum-validating actual BTC/SOL trade data; for L2, acquire a verified synchronized archive and use the hardened identity-bound replay. No positive net expectancy is established.
