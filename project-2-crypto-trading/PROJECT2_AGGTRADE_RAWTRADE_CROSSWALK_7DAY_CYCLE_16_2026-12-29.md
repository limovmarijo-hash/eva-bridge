# Project 2 — seven-day USD-M aggTrade/raw-trade crosswalk (cycle 16)

## Purpose

Cycle 15 completed a one-day crosswalk for BTCUSDT and SOLUSDT on 2026-12-26. Cycle 16 extends the same diagnostic across seven consecutive UTC daily archive pairs, 2026-12-20 through 2026-12-26, to check whether the observed ID-range, quantity and timestamp behaviour is stable across multiple days and archive boundaries.

This is not a Kline reconciliation and does not assume aggTrades and rawTrades are interchangeable.

## Binance USD-M aggregation semantics

The [official Binance USD-M Futures Aggregate Trade Stream documentation](https://developers.binance.info/en/docs/catalog/core-trading-derivatives-trading-usd-s-m-futures/api/ws-streams/market#aggregate-trade-streams) describes aggregation by same price and taking side over 100ms. Insurance-fund and ADL trades are not aggregated; RPI quantity is included in `q` without a separate tag.

Consequently, uncovered raw rows, numeric ID-span gaps, nonmatching rows and daily-boundary ranges are reported as diagnostic observations. They are not automatically treated as corruption or missing market trades.

## Method

For each symbol and each of the seven UTC dates, CI:
- downloads rawTrades and seven-column USD-M aggTrades ZIP archives and their SHA-256 sidecars;
- verifies checksums and ZIP CRC;
- validates raw trade IDs, timestamps, prices, quantities, quote quantities and maker flags;
- validates each aggTrade using the market-specific v6 parser;
- walks raw trade IDs against each aggregate's first/last underlying trade ID range;
- measures endpoint presence, numeric ID-span gaps, base/quote quantity matches, price/side mismatches, aggregate timestamp deltas and constituent time spans.

The diagnostic sets `review_required` only for internal endpoint anomalies or base/quote quantity mismatches. Expected archive-boundary observations and uncovered raw rows are retained in the report.

## Scope

This seven-day sample is not a 30-day raw/aggregate reconciliation and does not prove execution completeness. It is historical data-quality research for the PAPER-only Project 2. No live orders, funds, credentials, paid services, new dependencies or changes to main.
