# EVA Crypto Research Log — 2026-12-08

## Objective and safety
PAPER-only research. No live orders, funded accounts, API secrets, spending, or trading permissions. Strategy discovery remains the objective; bots are implementation details.

## Prior-artifact audit
Inspected the Library records for TICK 1.0/1.1/1.2, the 2026-11-27 through 2026-12-07 logs, the Bybit standard-book guard v2, and the public GitHub Project 2 directory and current files:
- `PROJECT2_CONTEXT.md`
- `eva_bybit_book_replay_guard_v3.py`
- `eva_bybit_replay_adapter_v2.py`
- `test_eva_bybit_replay_v2.py`
- `EVA_RESEARCH_LOG_2026-12-07.md`

The GitHub tree is ahead of the Library view: v3 guard and adapter v2 exist in the public Project 2 directory. This is now the latest source of truth for those files. The v3 guard adds timestamp-regression quarantine beyond the v2 Library artifact. Its seven adversarial tests cover timestamp regression, non-finite book levels, duplicate levels, equal-time sequence tie-break, future-book rejection, and non-finite trade rejection. The test module imports the v3 guard. No new test execution was performed in this run; do not describe the current GitHub state as freshly re-tested today.

Historical TICK findings remain unchanged:
- v1.1 train/test boundary state leak; v1.2/v1.3 reset fixes do not cure economic/execution flaws.
- Price-only first-uptick/fixed-target rows are not evidence of edge; holdout target selection and open end-of-test positions invalidate prior positive rows.
- TICK 1.4 is only a small Binance parsing/helper artifact, not a complete replay engine; it signs base quantity rather than quote notional.
- MICRO MOVEMENT is a useful public-data/PAPER collector, not a causal historical strategy test.
- Bybit v2 adapter uses static book snapshots; v3 guard handles standard snapshot/delta events but no historical synchronized archive has been obtained.
- No historical synchronized BTCUSDT/SOLUSDT trade + L2 event archive has yet been downloaded, checksum-verified, and audited.

## Major new external evidence: microstructure signal is not enough
Reviewed Pindza (2026), *Microstructure alpha: hierarchical learning and cross-asset transfer in cryptocurrency markets*, Frontiers in Blockchain, published 11 June 2026, DOI 10.3389/fbloc.2026.1811716:
https://www.frontiersin.org/journals/blockchain/articles/10.3389/fbloc.2026.1811716/full

The paper uses 3,417,972 one-minute Binance observations from six assets (AVAX, BTC, DOT, ETH, LINK, SOL), spot and USDT perpetuals, August 2025–February 2026. It tests spread proxies, realized volatility, momentum, VPIN, depth imbalance, OFI, Amihud and Kyle lambda with purged/embargoed walk-forward methods.

Important reported findings:
- Features contain some statistical information, but flexible LightGBM models overfit severely under proper temporal controls.
- No tested 5-minute long/short strategy survives the stated Binance VIP-0 fees plus half-spread cost model.
- Aggregate net Sharpe is deeply negative: AR(1) and 5-minute momentum -31.29 spot / -10.68 futures; OLS microstructure -52.05 / -18.42; LightGBM -50.30 / -16.98. Reported daily two-way turnover is 124–204x notional.
- Models trained on one asset do not transfer well to other assets; same-asset spot/futures transfer is materially stronger.
- The authors explicitly note limitations: Corwin–Schultz is a spread proxy, no full tick/L2 data, one exchange, and no queue-position, funding, borrow, or latency costs. Therefore their negative net results are a strong retail-fee warning, not a universal proof that every microstructure or cross-venue strategy is impossible.

Research decision:
1. Demote generic 5-minute H1 directional trading from “leading candidate” to a falsification/control family. Do not spend effort on larger ML models or threshold mining.
2. Keep H1 only as an event-level conditional-markout study. Its first question is whether signed aggressive quote flow + book state produces enough gross markout at horizons longer than 5 minutes, with a strict same-asset calibration and spread/depth regime filters.
3. Prioritize hypotheses that can plausibly reduce turnover or earn a structurally different return: same-asset spot/perpetual basis dislocation, cross-venue lead/lag with latency-aware execution, and low-frequency selective momentum/trend. All must include funding, fees, spread, borrow where relevant, and basis convergence risk.
4. Any passive market-making hypothesis remains gated on queue/fill/adverse-selection evidence and realistic maker fees/rebates; do not assume maker execution at mid or that every touched quote fills.

## Copy-trading evidence quality audit: Hyperliquid
Official Hyperliquid Info endpoint documentation says `userFills` returns at most 2,000 recent fills and `userFillsByTime` only reaches the latest 10,000 fills. It also exposes a separate TWAP-slice fills endpoint. This means a naive wallet audit can omit older fills and TWAP execution slices, producing biased holding times, turnover, and PnL reconstruction:
https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/info-endpoint

A current technical guide checked 2026-11-17 reports that the leaderboard is an undocumented public JSON file and that headline PnL/ROI can include spot activity; it documents a case where headline 30-day PnL did not correspond to perpetual PnL. Treat leaderboard data as a discovery index only, not verified performance:
https://senpi.ai/resources/learn/hyperliquid-historical-data-and-leaderboard-api

A separate third-party historical data guide updated 2026-12-01 states that each Hyperliquid match is represented by two fills sharing a trade ID; count unique trade IDs once for market volume, but retain each wallet-side fill for account-level fee/PnL analysis. It also describes the public API's 10,000-fill cap and the omission of TWAP slices from ordinary userFills calls:
https://ironflow.sh/guides/hyperliquid-trades-fills-data

Copy-trading protocol before any wallet ranking:
- separate perp-only from spot-inclusive PnL;
- retrieve ordinary fills and TWAP slices; deduplicate match-level market volume by trade ID;
- reconcile closed PnL, fees, funding, deposits/withdrawals where observable, equity series, open positions, and liquidation events;
- require a sufficiently long record and multiple market regimes;
- account for survivorship/leaderboard selection, public-copy latency, follower slippage, capacity and crowding;
- if complete history or capital-flow reconciliation is unavailable, label the wallet unverified and do not call it demonstrably profitable.

## Concrete next falsification sequence
A. Data feasibility: attempt a bounded public Bybit sample for BTCUSDT and SOLUSDT, but record separately what is truly available: historical trades, static order-book snapshots, and event-complete L2 deltas. Do not infer a historical delta archive from documentation for downloadable trades or snapshots. If event-complete L2 is unavailable, proceed only with a clearly labeled snapshot-only markout study.
B. H1 markouts: calculate conditional signed quote-flow and book-feature forward mid/bid/ask markouts at 1s, 5s, 30s, 1m, 5m, 15m and 60m; report sample coverage, stale-book distribution, spread and volatility regime. Use event-time as-of joins and no future book states.
C. Economic gate: show gross markout and break-even cost budget before strategy simulation. Apply conservative taker costs and explicit spread first. Maker case must be separate and include queue/fill probability and adverse selection.
D. If only very short horizons predict but cannot clear costs, reject H1 as a retail strategy and preserve it as a market-quality finding.
E. Test same-asset spot/perp basis and cross-venue lead/lag as separate strategies; never pool assets to hide asset-specific failure. For perps, include funding and mark/index basis.
F. Only after a candidate clears gross edge and execution gates should train/validation, expanding walk-forward, locked holdout, full PAPER simulation, and forward PAPER validation be run.

## Status
No new market data was downloaded or backtested in this run. No PnL was computed. The major concrete research update is a literature-based downgrade of generic short-horizon microstructure trading under retail fees, plus a stricter Hyperliquid copy-trader data-integrity protocol. No strategy is validated or called profitable.


## Additional execution and audit completed in the 08:51 run
Fetched the current v3/v2/test files from GitHub and inspected the exact committed source. Then executed the committed v4 guard logic and its v4 test suite in a local isolated Python workspace:
- `python -m unittest -v`: 10/10 passed.
- `python -m py_compile eva_bybit_book_replay_guard_v4.py test_eva_bybit_book_replay_guard_v4.py`: passed.

The 10 tests explicitly exercise the v4 guard itself (not just the separate snapshot adapter): finite snapshot and delta numbers, duplicate and unsorted snapshot levels, atomic rejection of malformed delta, timestamp regression quarantine, non-consecutive standard-channel update IDs, zero-size deletion, u=1 snapshot reset, and crossed-book quarantine. This closes the test-coverage gap identified above for the v3 guard's NaN comparisons and duplicate-level overwrite behavior.

The v4 implementation is present in GitHub:
- `eva_bybit_book_replay_guard_v4.py`
- `test_eva_bybit_book_replay_guard_v4.py`

This remains synthetic software validation only. It does not validate exchange captures, historical L2 archive availability, fills, markouts, or strategy returns.

## Current decision
Do not start a strategy backtest until a real timestamped market dataset is available. The next viable lower-scope experiment, if only archived trades plus sparse snapshots can be obtained, is a snapshot-only conditional markout study with explicit age/staleness strata; it must not be described as event-reconstructed L2. H1 is not yet a trading candidate.
