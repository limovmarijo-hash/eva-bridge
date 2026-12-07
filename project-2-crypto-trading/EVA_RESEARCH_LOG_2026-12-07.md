# EVA Crypto Research Log — 2026-12-07

## Objective and safety
PAPER/historical only. No live orders, funded accounts, API secrets, or spending.

## Prior-artifact audit
Read TICK 1.4, the 2026-12-06 Bybit guard and adapter, and the 2026-12-07 guard v2 log. TICK 1.4 remains a data-layer smoke harness, not a market replay engine. It signs base quantity rather than quote notional, has no real spread estimate, and its boundary/parameter guards are demonstrations rather than an integrated train/validation/locked-holdout engine. Old uptick/fixed-TP results remain invalid as proof.

## Reproduced prior tests
Materialized the saved Bybit standard-book guard v2, its seven-test synthetic suite, and the prior replay adapter. Ran:
- `python -m unittest -v test_eva_bybit_book_replay_guard_v2.py`: 7/7 passed.
- `python -m py_compile eva_bybit_book_replay_guard_v2.py eva_bybit_replay_adapter.py`: passed.

These are software-invariant tests, not exchange-capture validation or market-performance evidence.

## New adversarial findings
Additional probes found three adapter/guard weaknesses:
1. Guard v2 accepted a delta whose `u` and `seq` increased while both `ts` and matching-engine `cts` moved backwards. That would make event-time replay non-monotonic.
2. Snapshot adapter accepted `NaN` as a bid price because comparisons against NaN are false.
3. Snapshot adapter did not reject duplicate price levels; and `asof_book` selected the first book row on equal timestamps even when a later cross-sequence was available.

## Corrective work
Created separate, non-destructive files:
- `eva_bybit_book_replay_guard_v3.py`: standard-channel guard now quarantines a stream if system or matching-engine timestamp regresses, while preserving the standard-vs-full-depth protocol distinction.
- `eva_bybit_replay_adapter_v2.py`: rejects non-finite/non-positive book levels and duplicate/non-monotonic levels; carries `seq`; as-of selection breaks equal-`cts` ties by the higher sequence and never selects a future book.
- `test_eva_bybit_replay_v2.py`: seven new adversarial regression tests.

Combined test run: 14/14 passed (7 existing guard tests + 7 new tests). Both new Python modules passed `py_compile`.

## Official protocol evidence checked
Bybit standard orderbook documentation says snapshots replace local state, zero-size deltas delete a level, and the `u=1` restart snapshot replaces local state; `cts` is the matching-engine timestamp and can be correlated with trade `T`. It also notes repeated same-`u` level-1 snapshots during no-change periods. Source: https://bybit-exchange.github.io/docs/v5/websocket/public/orderbook
The separate full-depth feed is delta-only, requires REST snapshot plus buffered-delta reconciliation, and explicitly specifies consecutive `u`; it must remain a separate protocol. Source: https://bybit-exchange.github.io/docs/v5/websocket/public/full-ob
Bybit's recent-trade endpoint documents taker side, execution ID, trade time, and trade sequence. It also says archived historical trades can be downloaded from the website. Source: https://bybit-exchange.github.io/docs/v5/market/recent-trade
RPI orders are excluded from the standard book feed and must not be silently merged into displayed depth. Source: https://bybit-exchange.github.io/docs/v5/websocket/public/orderbook

## Data and strategy status
No historical synchronized BTCUSDT/SOLUSDT trade + standard L2 event archive was downloaded or audited in this run. No conditional markout, strategy backtest, walk-forward, or PnL was computed. The documented archive option applies to historical trades; it does not establish an event-complete historical L2 delta archive.

H1 remains unproven: signed aggressive quote flow + book imbalance/microprice + spread/depth/volatility filter. Next gate is a real, bounded, synchronized trade + L2 sample with coverage/sequence/time-quality audit. If historical L2 events cannot be obtained, downgrade to a separately labeled snapshot-only markout study. No profitability claim.


## Additional archive-source probe (same run)
A current third-party downloader repository documents public Bybit Spot daily trade CSVs at public.bybit.com/spot and daily Spot order-book snapshot/delta ZIPs at quote-saver.bycsi.com/orderbook/spot, with CRC/gzip integrity checks. This is a useful concrete lead, but it is not an exchange endorsement and the downloader's claimed coverage/availability must be verified file-by-file. Official Bybit recent-trade docs independently confirm downloadable archived historical trades, but do not by themselves prove the historical L2 archive format/coverage.
Attempted direct directory access from the execution container for both quote-saver.bycsi.com/orderbook/spot/BTCUSDT and public.bybit.com/spot/BTCUSDT; both failed DNS resolution (`Temporary failure in name resolution`). Therefore no archive bytes, ZIP CRC, gzip CRC, coverage or trade/book synchronization were verified. This is a runtime network/DNS block, not evidence that the archives do not exist.
