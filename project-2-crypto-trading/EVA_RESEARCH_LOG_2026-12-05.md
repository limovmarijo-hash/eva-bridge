# EVA Crypto Research Log — 2026-12-05

## Objective
Continue PAPER-only strategy discovery. No live orders, funded accounts, API secrets, or spending. Do not send routine user reports.

## Prior-artifact audit
- Re-read Project 2 context in the public EVA repository and searched the Library for TICK 1.0–1.3, the 1.4 helper, and prior daily logs.
- Confirmed the historical TICK baseline remains invalid as proof of edge: trade-price-only trigger, fixed target selection on a short holdout, too few closed trades in positive rows, and open positions at test end.
- Read the complete Library copy of `eva_bybit_replay_adapter.py` (100 lines). It is a useful normalizer/feature prototype, not an event-replay engine.

## New adapter audit findings
1. The adapter stores only a timestamp in `Book`; it discards Bybit `u` update ID and `seq` cross-sequence. It also discards trade `seq`. Millisecond timestamps can tie, so sorting only by timestamp cannot establish event order. Replay must preserve and use sequence fields; otherwise equal-time trade/book ordering is ambiguous.
2. `asof_book()` correctly avoids a book timestamp later than the trade event, but it does not resolve same-millisecond ordering. A strict signal decision must occur after all input events are observable, with an explicit compute/network latency delay before simulated order arrival.
3. `Book.from_bybit_snapshot()` parses a full snapshot only. It cannot consume WebSocket deltas. A delta requires a maintained price-level map, delete-on-zero semantics, update-ID continuity checks, and full reset on a new snapshot/restart. Never treat a delta payload as a complete book.
4. The feature function computes depth imbalance from base-quantity sums. Keep this as one feature, but add quote-notional depth and distance-banded depth; raw base quantities across price levels are not directly comparable in economic value.
5. The adapter has no RPI field. Standard Bybit order-book messages exclude Retail Price Improvement orders, but Bybit now documents a separate RPI order-book endpoint/stream. For conservative public-book execution tests, record standard-book-only as a limitation; separately test whether RPI visibility materially changes displayed liquidity if compatible historical data exists.
6. The current `signed_flow()` includes trades at `end_ts_ms`. This is mathematically causal only if the decision is explicitly after that trade has arrived and been processed. In replay, use an event-time cutoff plus a nonzero decision/transport latency; do not fill at the signal timestamp or at the already-consumed trade price.

## Verified external documentation (checked 2026-12-05)
- Bybit REST orderbook returns a snapshot with bids/asks, system timestamp `ts`, update ID `u`, cross-sequence `seq`, and matching-engine timestamp `cts`; RPI orders are excluded from this standard endpoint.
- Bybit public trade records expose taker side, trade size, price and millisecond fill time; the documentation points to separately downloadable archived historical trades.
- Bybit WebSocket orderbook is snapshot + delta. Deltas update price levels; size zero deletes a level; a new snapshot must reset the local book. Depth and update cadence vary by channel. The standard stream excludes RPI; a separate RPI endpoint/stream is documented.
- Bybit documents historical downloadable OHLCV and trade CSVs, but this run did not retrieve a historical synchronized L2 archive or verify its exact coverage, cadence, sequence completeness, or checksum.

Sources:
- https://bybit-exchange.github.io/docs/v5/market/orderbook
- https://bybit-exchange.github.io/docs/v5/market/recent-trade
- https://bybit-exchange.github.io/docs/v5/websocket/public/orderbook
- https://bybit-exchange.github.io/docs/v5/websocket/public/trade
- https://bybit-exchange.github.io/docs/v5/market/rpi-orderbook
- https://bybit-exchange.github.io/docs/v5/websocket/public/orderbook-rpi
- https://bybit-exchange.github.io/docs/

## Strategy and evidence decision
H1 remains a falsification hypothesis, not a strategy claim:
- signed aggressive quote-volume flow;
- L1 and multi-level book imbalance;
- microprice displacement;
- spread, quote-depth and realized-volatility regime;
- optional RPI-aware liquidity diagnostics where data permits.

Do not assume an order-book signal is executable. Compare:
- immediate taker fills against ask/bid plus measured spread, latency and impact stress;
- passive maker fills with conservative queue-ahead, cancellation, partial-fill and adverse-selection assumptions;
- no-signal/time-matched and random-entry controls;
- price-only momentum and reversal baselines.

For any event, preserve exchange sequence IDs and both system/matching-engine clocks. Build a deterministic snapshot/delta state machine and reject gaps/resets until a fresh snapshot. Freeze the strategy before opening a locked holdout. Every position must close within the test window.

## Costs and status
The old 0.10% fee/side + 0.02% slippage/side implies 0.24% round-trip before explicit spread; it is a conservative stress anchor, not an observed universal fee schedule. Actual venue/product fee tier and spread must be separate inputs. No market PnL was computed in this run because no synchronized historical trade + L2 archive was downloaded. Synthetic code checks are not market evidence.

## Next concrete gate
Obtain one real BTCUSDT and SOLUSDT Bybit linear historical sample and its metadata. Verify archive URL/source, UTC coverage, row counts, checksum if provided, timestamp units, duplicate IDs, monotonic sequence, snapshot/delta semantics, gaps, and whether RPI is represented. Only then run event replay and markout analysis. No profitability claim until net expectancy survives costs, walk-forward folds, a locked holdout and forward PAPER validation.
