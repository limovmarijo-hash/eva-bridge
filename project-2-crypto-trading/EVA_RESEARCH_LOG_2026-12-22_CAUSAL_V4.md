# EVA research log — 2026-12-22: strict causal cutoff v4 and data-access retest

## Scope
PAPER/historical only. No funded activity, live orders, trading API keys, or real money.

## Source-of-truth audit
Fetched current default-branch GitHub files:
- `eva_tick_quote_flow_v3.py`, blob SHA `b8b684d723dbbb346f08b92f04c04274156ca373`
- `test_eva_tick_quote_flow_v3.py`, blob SHA `06bd1937b5a802b73079e4a73c4f78801990a05e`
- `EVA_RESEARCH_LOG_2026-12-21_SOURCE_AUDIT.md`, blob SHA `1f8ff5d70e31044f7299a86c1c872cc9441a404a`

v3 still uses timestamp-only inclusive cutoff (`bisect_right`) and magnitude-based timestamp-unit inference. Its descriptive `decision_after_event_required` flag does not enforce event availability. This is a real contract limitation for same-timestamp events, not proof that all prior outputs were leaked. No strategy simulator or market results are present in v3.

## Concrete implementation and tests
Created separate, non-destructive v4 module and test suite:
- `eva_tick_causal_flow_v4.py`
- `test_eva_tick_causal_flow_v4.py`

v4 requires an explicit `ms` or `us` timestamp unit at parse/ingest, validates positive finite Decimal price/quantity and strict buyer-maker bool, and validates chronological timestamp / increasing aggregate ID. Its feature window is `[cutoff-lookback, cutoff)`, where `cutoff = decision_ts - latency`. `bisect_left` excludes every event with timestamp equal to cutoff, so equal-timestamp ordering is never guessed. The returned metadata exposes cutoff and latency.

Executed locally in the active container:
- `python -m unittest -v`: **10/10 passed**
- `python -m py_compile eva_tick_causal_flow_v4.py test_eva_tick_causal_flow_v4.py`: passed

These are synthetic software tests only. They do not validate exchange data, a trading simulator, or profitability. The v4 class still requires a trusted upstream manifest to bind symbol/venue/unit to the actual downloaded file and checksum; that manifest/download layer is not yet implemented.

## Data acquisition retest
Attempted direct HTTP HEAD requests for:
- Binance Spot BTCUSDT 2026-12-21 aggTrades checksum file
- Bybit Spot BTCUSDT 2026-12-19 ob200 archive

Both failed in the execution container with DNS resolution errors (`Could not resolve host`). No bytes downloaded and no checksum verified.

Official Binance public-data documentation was checked today. It confirms daily/monthly archive availability, Spot aggTrades fields (aggregate trade ID, price, quantity, first/last trade IDs, timestamp, buyer-maker, best-match), Spot microsecond timestamps since 2025-01-01, and adjacent SHA-256 checksum files. This is source/schema confirmation, not evidence that the specific 2026-12-21 files were acquired. Source: https://github.com/binance/binance-public-data . The official market-data-only docs list public aggTrades, depth and bookTicker endpoints without authentication: https://github.com/binance/binance-spot-api-docs/blob/master/faqs/market_data_only.md . Historical depth endpoint access does not reconstruct historical order-book state.

## Research status
- New v4 synthetic tests: 10/10 passed.
- New market data downloaded: 0.
- Verified checksums: 0.
- Market observations analyzed: 0.
- Backtests / walk-forward folds / final holdout: 0.
- Net expectancy: not established.
- The previous uptick/fixed-TP rows remain invalid as proof of edge; no strategy is promoted.

## Next gate
Acquire checksum-verified BTC and SOL trade files and, if available, synchronized L2 data. Validate coverage, timestamp units, ID continuity, duplicates, gaps, and book sequence before feature work. Then pre-register mean-reversion and high-selectivity aggressive-flow momentum hypotheses, compare time-aligned/no-signal/random/buy-hold controls, and run train/validation-only parameter selection with independent flat fold state and one untouched final holdout. aggTrades alone cannot establish bid/ask spread, queue priority, or executable fills.
