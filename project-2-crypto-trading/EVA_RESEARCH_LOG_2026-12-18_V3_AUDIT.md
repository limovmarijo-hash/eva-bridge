# EVA research log — 2026-12-18: v3 source/provenance audit

## Scope and evidence
- Re-read the current public-branch files `eva_tick_quote_flow_v3.py`, `test_eva_tick_quote_flow_v3.py`, and `PROJECT2_CONTEXT.md` through GitHub.
- Current source blob SHAs observed:
  - v3 implementation: `b8b684d723dbbb346f08b92f04c04274156ca373`
  - v3 test file: `06bd1937b5a802b73079e4a73c4f78801990a05e`
  - project context: `31760a473b80dde8d266af8b4d816e05239a10d9`
- The test file contains eight unittest methods. The project context's earlier 2026-12-17 narrative says 7/7 tests passed, while the subsequent amendment says 8/8. This is a provenance/reporting inconsistency. Do not treat either count as independently re-executed in this run.

## Code review findings
1. The v3 tape is immutable and validates ordering once at ingestion. The as-of query uses binary search and excludes rows with timestamp greater than the decision timestamp. This is a useful improvement over v2's whole-input validation during each query.
2. The query boundary is timestamp-only. If several aggregate trades share the same microsecond timestamp, the query includes all of them. That is causal only for a decision made after the entire timestamp bucket has become observable. It is not sufficient for an event-level decision made between rows sharing that timestamp. A future replay harness must either define decisions only after a completed timestamp bucket plus explicit latency, or use a compound event key (timestamp, aggregate ID) and a documented arrival/order model.
3. `normalize_timestamp` selects units by magnitude (>=1e14 treated as microseconds; >=1e11 treated as milliseconds). This matches ordinary contemporary epoch ms/us values, but does not validate the date-specific contract or retain the raw unit/provenance. Dataset ingestion should enforce the known source schema and expected unit by market/date, rather than relying solely on magnitude.
4. The tape enforces strictly increasing aggregate IDs and nondecreasing timestamps, but does not itself establish that the source file is complete, gap-free, checksum-verified, or that its IDs belong to one symbol/day. Symbol and venue labels are caller-supplied metadata, not authenticated from each row. These are ingestion-manifest responsibilities.
5. The feature is signed quote notional from price × quantity and buyer-maker flag. It remains a trade-flow proxy, not order-book OFI, bid/ask spread, queue position, or executable fill evidence.

## Data acquisition attempt
- Official Binance Public Data documentation was checked. It says daily/monthly public archives are available, Spot aggTrades include aggregate ID, price, quantity, first/last trade IDs, timestamp, buyer-maker flag and best-match flag; Spot timestamps from 2025-01-01 are microseconds. The official download helper supports symbol/date selection and checksum download.
- Direct access to the exact 2026-12-17 BTCUSDT and SOLUSDT daily archive checksum URLs was attempted through the available retrieval path but the host was inaccessible. No ZIP or checksum was downloaded; no SHA-256 was verified.
- Official reference: https://github.com/binance/binance-public-data (README and downloader documentation).

## What was not done
- No BTC/SOL market dataset was loaded.
- No conditional markout, mean-reversion test, momentum test, PAPER replay, transaction-cost simulation, train/validation split, walk-forward, or holdout evaluation was run.
- No profitability result is claimed.

## Next gate
1. Implement timestamp-bucket/compound-event-key semantics and date-aware timestamp validation in ingestion tests.
2. Build an archive manifest recording exact URL, symbol, venue, date range, byte size, checksum source/result, row count, first/last IDs and timestamps, duplicates/gaps, and schema version.
3. Obtain synchronized trade + historical L2 data if making execution claims. aggTrades alone cannot establish spread, queue position, latency, or fillability.
4. Pre-register rare-event mean-reversion and aggressive-flow/volatility momentum hypotheses; compare with time-matched no-signal, random-entry, and buy/hold controls.
5. Choose parameters only on train/validation, reset every fold's portfolio state, use expanding walk-forward, and open the final holdout once after freezing the full procedure.

Strict PAPER/historical only. No live orders, funded activity, or trading API keys.
