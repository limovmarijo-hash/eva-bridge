# EVA Crypto Research Log — 2026-12-13

## Scope and prior-artifact audit
Read the complete committed 2026-12-12 log, fetched the exact committed v5 replay guard, v6 patch and reviewed the Library audit trail (2026-11-27 onward). No prior PnL claim was accepted.

Confirmed prior status:
- TICK 1.0/1.1 positive rows are invalid as evidence: short multi-target holdout, open positions, missing spread/queue/latency; 1.1 also had a previous-price boundary leak.
- TICK 1.2/1.3 boundary reset fixes state contamination only; 1.4 is a feature/data guard, not a complete replay. 1.4 signed flow is base quantity, not quote notional.
- MICRO MOVEMENT is a collector, not a validated historical causal strategy.
- v5/v6 book replay is not safe for multi-instrument/multi-topic ingestion: it never checks event.topic or data.s. v6 inherits this defect and also inherits float price keys and bounded 50-level semantics.

## Fresh official protocol verification
Opened current Bybit official standard order-book documentation:
https://bybit-exchange.github.io/docs/v5/websocket/public/orderbook

Verified:
- Standard topic identity is `orderbook.{depth}.{symbol}`; payload `data.s` carries the symbol.
- Standard depths include 1/50/200/1000; snapshot replaces local state; delta updates/deletions are applied to that state.
- `u=1` denotes a restart snapshot. For standard feeds, do not impose full-depth consecutive-u semantics.
- `seq` compares timing across depth feeds; smaller values are earlier, but it is not documented as a consecutive counter.
- `cts` is matching-engine time and can be correlated with public trade `T`.
- Standard book excludes RPI orders. Bybit has a distinct RPI book topic; ordinary book depth must not be described as total displayed liquidity.

Official full-depth documentation separately confirms delta-only delivery, REST snapshot/buffer bootstrap, consecutive `u` within a session, and non-consecutive `seq`. This validates keeping standard and full-depth replay protocols separate:
https://bybit-exchange.github.io/docs/v5/websocket/public/full-ob

## Concrete code change
Added an identity-bound wrapper, without editing v5 or v6:
- `eva_bybit_book_replay_guard_v7.py`
- `test_eva_bybit_book_replay_guard_v7.py`

The v7 wrapper binds one instance to one exact symbol and standard depth/topic; it rejects missing/mismatched topic or payload symbol before state mutation and quarantines the book until a valid snapshot. Seven regression tests cover valid snapshot, cross-symbol snapshot/delta, wrong depth, missing topic/symbol and recovery.

These tests were authored but NOT executed in this automation runtime. No claim that they pass.

## Data acquisition status
No raw Bybit archive was downloaded in this run. The previously documented third-party reverse-engineered archive API remains a retrieval lead only; it is not current official confirmation and no endpoint response, file hash, CRC, coverage or synchronized trade/L2 integrity is available. The runtime's earlier DNS failure remains unresolved. Therefore no conditional markout, replay, backtest, walk-forward, locked holdout or PnL is claimed.

## Strategy status / next falsification step
H1 (signed quote flow + book imbalance/microprice + liquidity regime), M1 (selective market making with adverse selection) and F1 (cross-venue funding differential) remain separate unvalidated hypotheses. Before H1, obtain and checksum a real BTCUSDT/SOLUSDT trade + L2 archive; bind every row to venue/category/symbol/depth and retain both system and matching-engine timestamps. If exact event synchronization is absent, downgrade to trade-only markout or snapshot-only analysis. F1 requires forecast funding known before entry, both-leg executable prices, fees, funding cashflows, basis mark-to-market and legging risk. No strategy has passed net-of-costs OOS or forward PAPER validation.
