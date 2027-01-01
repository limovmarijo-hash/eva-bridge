# Project 2 archive index recheck — 2027-01-01

## Scope and evidence boundary

Historical/PAPER-only. This is an archive-availability audit, not a market-data analysis. No trading keys, funded activity, live orders, strategy changes, or local runtime changes.

## Fresh index observations

The current public Bybit Spot order-book directory pages were re-opened on 2027-01-01:

- BTCUSDT index: https://quote-saver.bycsi.com/orderbook/spot/BTCUSDT/
- SOLUSDT index: https://quote-saver.bycsi.com/orderbook/spot/SOLUSDT/

The refreshed BTCUSDT and SOLUSDT pages both list daily `ob200` ZIP filenames through **2026-12-30**. Therefore **2026-12-30 is the latest jointly listed date** visible for both symbols at this recheck on 2027-01-01.

Exact candidate paths:
- `https://quote-saver.bycsi.com/orderbook/spot/BTCUSDT/2026-12-30_BTCUSDT_ob200.data.zip`
- `https://quote-saver.bycsi.com/orderbook/spot/SOLUSDT/2026-12-30_SOLUSDT_ob200.data.zip`

This updates the earlier 2026-12-21 source audit's directory endpoint of 2026-12-19. The earlier endpoint was accurate for that earlier observation; it is now stale.

## Acquisition attempt and result

- Rechecked both public directory indexes on 2027-01-01. The BTCUSDT and SOLUSDT listings now both expose the 2026-12-30 `ob200` filenames.
- Opened both exact 2026-12-30 ZIP URLs through the available web retrieval path; both file endpoints returned internal/inaccessible responses. An independent runtime DNS attempt to the archive host also failed before any HTTP response.
- No ZIP bytes were acquired. No archive member list, byte size, SHA-256, row/message count, timestamps, sequence continuity, duplicate count, or cross-symbol synchronization was verified.
- No order-book replay, markout, backtest, walk-forward, or PnL calculation was run.

The directory listing is evidence of a published filename only. It is not evidence that the underlying archive is downloadable, complete, valid, or synchronized.

## Research decision

Do not start or report the three-day BTC/SOL historical markout validation until actual trade and book bytes are available and pass the dataset manifest gate.

Required gate remains:
1. Acquire a common BTCUSDT/SOLUSDT date range from actual trade and book archives.
2. Record exact URLs, byte sizes, SHA-256 values, ZIP members, schemas, timestamp units, row/message counts, first/last timestamps and IDs, duplicates, gaps, and missing intervals.
3. Validate Bybit snapshot/delta reset and sequence semantics before book reconstruction.
4. Join trades and book observations causally with explicit availability/processing latency.
5. Only then compute pre-registered causal markouts with time-matched controls. No parameter tuning or profitability claim from the data-acquisition audit.

## Status at this check

- Common latest Bybit Spot ob200 index date: 2026-12-30.
- ZIP files acquired: 0.
- Checksums verified: 0.
- Market observations analyzed: 0.
- Three-day markout validation: not run.
- Positive net expectancy: not established.

No live trading. PAPER/historical only.
