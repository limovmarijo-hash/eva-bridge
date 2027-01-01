# Project 2 — USD-M aggTrade/raw-trade crosswalk diagnostic (cycle 15)

## Why this follows cycle 14

Cycle 14 verified 110,380,686 rows across 60 daily USD-M aggTrades archives. The next useful question is semantic: how do the archive's aggregate trade ID ranges map to the underlying raw-trade archive?

This is a diagnostic crosswalk, not a claim that aggTrades and rawTrades are interchangeable and not a Kline reconciliation.

## Official aggregation semantics

The official [Binance USD-M Futures Aggregate Trade Stream documentation](https://developers.binance.com/en/docs/catalog/core-trading-derivatives-trading-usd-s-m-futures/api/ws-streams/market#aggregate-trade-streams) states that:
- market fills are aggregated by the same price and taking side over 100 milliseconds;
- insurance-fund and ADL trades are not aggregated;
- RPI order quantity is included in `q` without a separate tag.

Therefore, raw trades that do not appear in aggTrades, or raw rows inside a reported first/last ID range that do not match the aggregate's price/side, are recorded as observations rather than automatically treated as corruption. The archive's seven-column UM schema remains distinct from the current REST/stream JSON payload, which has additional fields such as `nq` and `st`.

## Diagnostic method

For BTCUSDT and SOLUSDT on 2026-12-26 UTC, the diagnostic:
- verifies rawTrades and aggTrades ZIP SHA-256 sidecars and CRC;
- validates raw trade IDs, timestamps, prices, quantities, quote quantities and maker flags;
- validates each seven-column UM aggTrade through the v6 parser;
- walks the raw-trade stream against each aggTrade's first/last underlying trade ID range;
- measures endpoint presence, numeric ID-span gaps, raw quantity and quote-quantity sums, price/side matches, timestamp delta from the last raw trade, and raw group span;
- separates expected archive-boundary observations from internal endpoint mismatches.

The report is always labelled `DIAGNOSTIC_COMPLETE`; `review_required` is set only for internal endpoint anomalies or base/quote quantity mismatches. Uncovered raw rows and non-exact ranges are reported, not silently discarded or automatically called errors.

## Scope and safeguards

This does not reconstruct minute Klines from aggregate timestamps, infer execution completeness, or make trading claims. It is historical data research for the PAPER-only Project 2. No live orders, funds, credentials, paid services, new dependencies, or changes to main.
