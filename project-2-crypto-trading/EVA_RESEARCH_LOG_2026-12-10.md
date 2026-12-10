# EVA Crypto Research Log — 2026-12-10

## Scope and safety
PAPER/historical research only. No live orders, funded activity, trading API keys, or use of real funds.

## Source audit performed
Fetched the current public Project 2 files directly from GitHub:
- `eva_bybit_book_replay_guard_v5.py` (blob SHA `661d6fd24019dfcd0b42f1b1d7dd0cf94fe30d8a`)
- `test_eva_bybit_book_replay_guard_v5.py` (blob SHA `bd8799235b922e33f13b267a78695ffdb2961539`)
- `PROJECT2_CONTEXT.md` (blob SHA `7f1ce11cb0d7e8454298d23cfdff23758b2c056b`)

The prior 2026-12-09 log records py_compile and 11/11 synthetic unit tests passing. This run inspected the committed source and test coverage; it did not rerun those tests in the user's Windows environment.

## New source-level findings in v5
1. `_apply_side()` does not reject duplicate price keys within a single delta side. Repeated entries for one price are applied sequentially, so the final row silently wins. Exchange payloads should not be assumed malformed-free; add an explicit per-side duplicate-key check and a regression test before using this guard for data intake.
2. The guard retains only `max_levels` levels (default 50). This is a bounded top-of-book representation, not a complete order book. Any future depth/impact calculation must be restricted to the retained depth and must not infer liquidity beyond the captured range. When a price level outside the retained range changes, truncation can discard it; later top-of-book evolution may therefore be incomplete if the feed does not reintroduce the needed level.
3. `_integer()` is intentionally strict for non-canonical numeric strings; the actual archive decoder must preserve the exchange's documented integer representation and report rejected records rather than silently coercing them.
4. v5 validates snapshot price ordering and delta numeric values, and quarantines the book after a rejected event. These are useful software invariants, not proof of complete packet capture, historical archive integrity, or executable fills.

## Official protocol check (2026-12-10)
Bybit's current standard orderbook documentation states:
- a new snapshot replaces local state;
- delta size zero deletes a price level;
- standard feed `u` is an update ID; `u=1` denotes a restart snapshot;
- level-1 can repeat a same-`u` snapshot after three seconds without book changes;
- `seq` is a cross-sequence comparator, and `cts` is matching-engine time correlatable with public-trade `T`;
- standard orderbook messages omit RPI orders.
Source: https://bybit-exchange.github.io/docs/v5/websocket/public/orderbook

The full-depth channel is a separate delta-only protocol. It requires REST snapshot + buffered-delta reconciliation, consecutive `u` within a session, reset handling, and special handling of `seq` and snapshot matching. Do not feed full-depth events through the standard-channel guard.
Source: https://bybit-exchange.github.io/docs/v5/websocket/public/full-ob

Bybit's recent-trade API documents taker side (Buy/Sell), execution ID, trade time in milliseconds, and `seq`; it also says archived historical trades can be downloaded separately. This does not establish that a synchronized historical L2 event archive is available for the same dates.
Source: https://bybit-exchange.github.io/docs/v5/market/recent-trade

## Research decision
- Keep v5 as a synthetic-tested prototype, not a certified historical replay engine.
- Next code gate: reject duplicate price keys per delta side, add regression tests, and explicitly label the bounded-depth limitation in all derived features.
- Next data gate: obtain an actual BTCUSDT/SOLUSDT historical trade sample plus a matching event-complete L2 archive; record exact URLs, byte sizes, checksums, coverage, duplicate/stale IDs, timestamp ranges, sequence resets, gaps, and trade/book clock alignment.
- If only trades or periodic snapshots are available, downgrade the study to trade-only or snapshot-only conditional markouts. Do not claim event-reconstructed L2 or queue position.
- Only after the data gate: calculate causal executable-side markouts at predeclared horizons, with latency/impact stress. Compare rare mean-reversion and selective signed-flow momentum with time-matched no-signal, random-entry, and buy/hold controls. Parameter selection stays in train/validation; use expanding walk-forward; preserve one untouched holdout.

## Strategy evidence status
No historical trade+L2 dataset was downloaded or checksum-verified in this run. No conditional markout, market backtest, trade count, walk-forward PnL, or holdout result was computed. The old TICK/TP outcomes remain exploratory and are not evidence of positive net expectancy. No strategy is validated.

## Cost model reminder
The 0.24% round-trip figure remains a minimum stress assumption (historically 0.10% fee + 0.02% slippage per side), not a universal or fully observed spread-inclusive cost. Actual fee tier, entry/exit spread, impact, latency, and fill uncertainty must be modeled separately. aggTrades alone cannot supply historical bid/ask, queue position, or execution certainty.


## Additional data-access discovery (same run)
The public Bybit Spot trade archive directory was opened successfully for BTCUSDT:
https://public.bybit.com/spot/BTCUSDT/

The directory index exposes monthly CSV.GZ files from 2022-11 through 2026-11 and daily CSV.GZ files through 2026-12-09 (the directory was viewed on 2026-12-10). This is a concrete discovery that the prior blanket DNS-block statement should be narrowed: at least the directory index is reachable from the web retrieval layer, and a daily BTC trade archive is listed. It does not prove that the compressed payload can be downloaded into the research runtime; an attempt to open/download the exact CSV.GZ payload was not successful in this run.

Important: this is trades-only data. It does not provide bid/ask snapshots, queue position, or event-complete L2 history. A trade-only conditional-markout study can be prepared from it, but cannot be described as an executable L2 replay. Before any signal test, download a bounded daily BTC and SOL sample, verify gzip CRC and row schema, deduplicate by execution/trade identifiers if available, sort/validate timestamps, inspect missing intervals, and document file hashes. Do not infer the order-book spread from trade prices.
