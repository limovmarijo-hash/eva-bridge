# EVA research log — 2026-12-20: source re-audit and Bybit archive coverage

## Scope and safety
Historical/PAPER research only. No live orders, funded activity, trading API keys, or real funds. No market backtest was run in this execution.

## Repository provenance re-check
Fetched current default-branch files through the connected GitHub integration:
- `project-2-crypto-trading/PROJECT2_CONTEXT.md`, blob SHA `a1606699f7b66ee0133351665e2b88d215233c8b`
- `eva_tick_quote_flow_v3.py`, blob SHA `b8b684d723dbbb346f08b92f04c04274156ca373`
- `test_eva_tick_quote_flow_v3.py`, blob SHA `06bd1937b5a802b73079e4a73c4f78801990a05e`
- `EVA_RESEARCH_LOG_2026-12-19_SPOT_L2_SOURCE.md`, blob SHA `5cc58721ad1d2df94a5266aa6bd516e564770645`

The current v3 code still validates positive finite Decimal price/quantity, strict boolean buyer-maker, chronological tape ordering, strictly increasing aggTrade IDs, and symbol/venue labels. It still uses timestamp-only inclusive cutoff via `bisect_right`, so event-level decisions inside a same-timestamp bucket cannot be represented. This is a conditional leakage/causality risk, not proof that all v3 outputs are leaked. Safe use requires an explicit post-bucket decision contract and conservative data/processing latency, or a richer event key where source ordering is valid and preserved.

The timestamp normalizer still uses magnitude heuristics (ms vs us). It should be constrained by exchange/market/date-specific source schema and validated against plausible date ranges. Tape labels are caller-supplied; the ingest manifest must bind the tape to the actual archive URL, market, symbol, date, and checksum.

The current test file contains eight unittest methods. This run fetched source and reviewed it; it did not execute Python or rerun those tests. Do not describe 8/8 as newly rerun today.

## Fresh archive-directory verification
Opened current public directory listings:
- BTCUSDT Spot ob200: https://quote-saver.bycsi.com/orderbook/spot/BTCUSDT/
- SOLUSDT Spot ob200: https://quote-saver.bycsi.com/orderbook/spot/SOLUSDT/

Both current listings visibly expose daily filenames from 2025-04-29 through 2026-12-19. This updates the previous 2026-12-17 visible endpoint. The 2026-12-20 file is not listed in either current directory at time of inspection. The listing is an index, not proof of file integrity or successful data acquisition. The directory pages are large; do not infer completeness from a truncated search snippet. No ZIP bytes were obtained in this run; no SHA-256, archive member, row count, sequence continuity, or synchronization check was possible.

Exact archive pattern for the latest jointly listed date:
- `https://quote-saver.bycsi.com/orderbook/spot/BTCUSDT/2026-12-19_BTCUSDT_ob200.data.zip`
- `https://quote-saver.bycsi.com/orderbook/spot/SOLUSDT/2026-12-19_SOLUSDT_ob200.data.zip`

Direct file open/download was blocked by the retrieval environment; do not report the archives as downloaded.

## Research implications
1. Data-source discovery is complete enough to define a concrete acquisition path; actual acquisition remains blocked.
2. Before signal work, build an immutable dataset manifest with source URL, exchange/market/symbol/date, raw timestamp unit, byte size, SHA-256, ZIP members, schema, row/message counts, min/max timestamps, ID/sequence continuity, duplicates, and missing intervals.
3. For Bybit ob200, establish snapshot/delta semantics and sequence recovery from the official format before reconstructing a book. A 100-ms snapshot/delta stream still does not expose queue position or guarantee fills.
4. Join trade and book data only causally with explicit latency. Define decisions after a complete timestamp bucket if timestamp resolution cannot order individual same-time events.
5. Pre-register rare-event mean reversion and high-selectivity aggressive-flow/volatility momentum. Compare to time-matched no-signal observations, regime-matched random entries, and buy/hold.
6. Select parameters only on chronological train/validation folds; run expanding walk-forward with independent flat account state and forced closure at fold boundaries. Lock the final holdout until the entire protocol is frozen and open it once.
7. Model entry/exit fees, spread crossing, slippage and latency stress. The 0.24% floor is a preliminary cost hurdle, not proof of full costs or profitability.

## Evidence status
- Current source files fetched/reviewed: yes.
- Python test execution today: no.
- BTC/SOL archive ZIPs downloaded today: 0.
- Checksums verified today: 0.
- Market rows analyzed today: 0.
- Strategy backtest / walk-forward / holdout: not run.
- Positive net expectancy: not established.

## Decision
No strategy is promoted and no old uptick/fixed-TP result is rehabilitated. Concrete progress: fresh confirmation that both Bybit Spot L2 directory indexes currently list data through 2026-12-19, and a renewed source-level statement of v3's event-time contract. Next gate is byte-level acquisition and manifest validation, not indicator tuning.
