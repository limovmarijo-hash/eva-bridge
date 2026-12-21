# EVA research log — 2026-12-21: source-of-truth re-audit and archive availability

## Scope
PAPER/historical only. No live orders, funded activity, trading API keys, or real funds. No market backtest, markout, or PnL calculation was performed in this run.

## Re-read current repository artifacts
Fetched current default-branch versions through the GitHub connector:
- `PROJECT2_CONTEXT.md`, blob SHA `bf39454fcf692e2fbc377292773c05ea1ecc66f8`
- `eva_tick_quote_flow_v3.py`, blob SHA `b8b684d723dbbb346f08b92f04c04274156ca373`
- `test_eva_tick_quote_flow_v3.py`, blob SHA `06bd1937b5a802b73079e4a73c4f78801990a05e`
- `EVA_RESEARCH_LOG_2026-12-20_ARCHIVE_RECHECK.md`, blob SHA `acb281522e4f62571bdb493c7c40fea409427861`

### Source-level v3 audit
The current feature implementation remains a validated immutable aggTrade tape, with positive finite Decimal price/quantity, strict boolean buyer-maker, chronology/ID ordering and signed quote-notional flow. The cutoff is timestamp-only and inclusive. It cannot represent a decision made between two events sharing a timestamp. This is safe only under an explicit post-timestamp-bucket decision contract with conservative processing/market-data latency, or with a trusted event sequence key. The current boolean `decision_after_event_required` is descriptive and does not enforce that contract.

Timestamp unit conversion remains magnitude-based (ms/us). Production ingestion must instead bind the expected unit to the exchange/market/archive schema, retain raw timestamp and unit, and validate plausible UTC date range. Tape symbol/venue labels are caller-supplied; an archive manifest must bind them to source URL, venue, market, symbol, date and checksum.

The test source contains eight unittest methods. This run fetched and statically reviewed the file; it did not execute Python or rerun those tests. The earlier 8/8 result is a prior-run claim only, not a new verification today.

## Correction to archive-coverage claims
Freshly opened the full current Bybit Spot orderbook directory listings:
- BTCUSDT: https://quote-saver.bycsi.com/orderbook/spot/BTCUSDT/
- SOLUSDT: https://quote-saver.bycsi.com/orderbook/spot/SOLUSDT/

The actual opened directory pages end at **2026-12-19** for both symbols (BTC lines 598–602; SOL lines 598–602). They do not show 2026-12-20 or later. Some search snippets returned a misleading/stale list containing future December filenames; those snippets are not accepted as evidence. The full opened directory is the controlling source for this run.

Exact last jointly listed files:
- `2026-12-19_BTCUSDT_ob200.data.zip`
- `2026-12-19_SOLUSDT_ob200.data.zip`

This corrects the overly broad inference in search snippets, not the prior 2026-12-20 log, which had correctly recorded the directory endpoint as 2026-12-19. Direct binary retrieval remains blocked: a local HEAD request failed DNS resolution for `quote-saver.bycsi.com`. No ZIP bytes, SHA-256, member list, row/message counts, sequence continuity or synchronized trade/book join were obtained.

## Binance public trade archive path
Official Binance Public Data documentation confirms daily/monthly public archives, Spot aggTrades schema and microsecond timestamps for Spot from 2025-01-01. It also documents checksum files and a downloader supporting market type, symbol, date range and checksum retrieval:
- https://github.com/binance/binance-public-data
- https://github.com/binance/binance-public-data/blob/master/python/README.md

Direct opening of the exact 2026-12-20 BTCUSDT and SOLUSDT checksum URLs was not accessible through the web retrieval route, and the local runtime has no DNS resolution for the Bybit archive host. No Binance ZIP/checksum bytes were obtained either. Official documentation supports the archive method; it does not prove that these particular daily files were downloaded or verified.

## Research consequences
1. No fresh market data entered this run; no backtest, signal markout, train/test, walk-forward, or PnL result exists.
2. Do not claim that Bybit's public Spot ob200 files are already acquired. They are only listed through 2026-12-19 in the opened directory.
3. Binance aggTrades can support signed aggressive quote-notional features and causal trade-price markouts, but cannot provide historical bid/ask, queue priority, depth depletion or executable fills.
4. Bybit ob200 may support historical book reconstruction only after obtaining actual bytes and validating snapshot/delta semantics, sequence continuity, gaps and synchronized trades. It is not yet a usable dataset in this runtime.
5. The old uptick/fixed-TP results remain excluded as proof of edge. The 1.4 helper audit remains adverse; v3 is a feature component, not a strategy simulator.
6. Next acquisition gate: fetch one small overlapping BTC/SOL date from trade + book sources, save raw files, verify official checksum where available, inspect ZIP members/schema, count gaps/duplicates, validate book sequence/time and cross-source synchronization. Only then pre-register mean-reversion and high-aggressor-flow momentum markouts with time-matched/random controls.

## Status
- Data files downloaded: 0
- Verified archive checksums: 0
- New market observations: 0
- New backtests: 0
- Walk-forward folds: 0
- Positive net expectancy: not established
- Software tests re-executed today: no

No live trading activity. PAPER/historical only.
