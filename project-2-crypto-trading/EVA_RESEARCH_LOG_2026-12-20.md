# EVA Crypto Research Log — 2026-12-20

## Prior-artifact audit
Fetched and inspected the current public Project 2 context, the 2026-12-19 log, funding position replay v1 and funding ledger v2, plus both existing funding test files before adding anything. Existing TICK 1.0/1.1 findings remain excluded as edge evidence; TICK 1.4 remains a helper layer, not a complete simulator. H1/M1/F1 remain separate.

## Concrete F1 implementation advance
Funding position replay v1 resolves a latest-prior position snapshot. That is a useful guard but cannot reconstruct position exposure from partial fills or independently verify that supplied snapshots match fill history. Added `eva_funding_fill_replay_v1.py`, an event-sourced linear-perpetual PAPER position resolver:
- requires an explicit initial signed base position for each venue/symbol;
- applies signed fill deltas (+ buy, - sell) in timestamp/sequence order;
- excludes fills strictly after settlement;
- rejects fills sharing the exact settlement millisecond because exchange fill sequence and funding settlement ordering are not proven to share an ordering domain;
- checks duplicate fill sequence keys and duplicate settlements;
- checks reduce-only fills cannot increase or reverse an existing position;
- computes funding cashflow from the reconstructed position and supplied settlement mark/rate.

Fourteen local unit tests passed (14/14). Coverage includes initial long/short, partial fills, future-fill exclusion, same-millisecond ambiguity, reduce-only partial close and reversal rejection, duplicate sequence/settlement, missing initial state, symbol isolation, flat exposure, negative funding and non-finite input.

## Methodological limits
This is a deterministic position-accounting component, not a market-data result or full F1 backtest. It assumes the initial position is known and the fill stream is complete, correctly deduplicated and normalized to signed base-quantity deltas. It does not yet model contract multipliers for inverse contracts, hedge/one-way modes, liquidation, fees, execution price/basis PnL, funding mark provenance or partial-fill latency. It does not resolve fills at the exact settlement millisecond; those records must be excluded or supplied with an authoritative common sequence/order key. The 14 tests validate software cases only, not exchange semantics or strategy returns.

## Fresh source check
Binance's official public-data README confirms USD-M Futures aggTrades are sourced from `/fapi/v1/aggTrades` and contain aggregate ID, price, quantity, first/last trade IDs, timestamp and buyer-maker flag. Its official downloader supports selecting market type `um`, symbols, date ranges and checksum files. This is a credible trade-tape intake route, but not L2: aggTrades cannot establish queue position, executable passive fills, microprice or order-book OFI. Official sources: https://github.com/binance/binance-public-data and https://github.com/binance/binance-public-data/tree/master/python.
Binance's current REST docs state `/fapi/v1/aggTrades` is limited to the most recent 48 hours; historical backfill should use the archive, not assume REST supports multi-month retrieval: https://developers.binance.info/en/docs/catalog/core-trading-derivatives-trading-usd-s-m-futures/api/rest-api/market-data.

## Data access and results
No raw exchange dataset was downloaded in this run; no archive checksum, row coverage or sequence continuity was verified. No market replay, markout, backtest, walk-forward, funding PnL or strategy result was produced. The only executed analysis was local unit testing of the position accounting component. No profitability claim is made.

## Next falsification gate
Acquire one checksum-verified daily USD-M aggTrades archive for BTCUSDT and SOLUSDT from Binance Vision; record exact archive URL, checksum, byte size, CSV header, UTC bounds, row count, monotonic aggregate IDs, timestamp units and gaps. First compute signed aggressive quote-notional conditional markouts at predeclared 1s/5s/30s horizons with explicit spread/fee stress and time-matched/random controls. Do not call this OFI. Keep L2/microprice/queue hypotheses blocked until a synchronized and validated order-book event stream is available. For F1, obtain actual funding rows plus authoritative initial PAPER positions and complete fill deltas; keep ambiguous settlement-millisecond fills out.
