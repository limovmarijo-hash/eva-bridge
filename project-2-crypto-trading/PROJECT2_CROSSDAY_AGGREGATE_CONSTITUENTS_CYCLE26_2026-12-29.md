# Project 2 — cross-day aggregate constituent verification (cycle 26)

Date: 2026-12-29  
Scope: historical BTCUSDT USD-M public archives only; PAPER-only.

## Why this is the next useful check

Cycle 25 established that all 29 uncovered current-day raw IDs fall inside preceding-day aggTrades ID ranges. The raw sample timestamps, aggregate timestamps, prices, and taking-side flags also appear consistent with Binance's documented 100ms aggregation window. ID coverage alone does not prove that the matched aggregate is reconstructed by the actual raw rows on both sides of midnight.

## Isolated verification

For each of the four existing boundary samples:
- Verify the preceding-day aggTrades ZIP against its official SHA-256 sidecar and match its aggregate metadata to the cycle-25 crossday report.
- Verify both the preceding-day and current-day raw-trade ZIPs against their official SHA-256 sidecars.
- Recover every raw trade ID in the aggregate's inclusive first/last ID range from both raw archives.
- Require the combined IDs to be complete and contiguous, with at least one constituent from each UTC day.
- Require exact aggregate quantity and quote-quantity reconstruction, identical price and buyer-maker/taking-side flag, and every raw timestamp to be on its archive's UTC day and within the documented 100ms aggregation window.
- Add synthetic regressions for missing IDs, quantity mismatch, timestamp-window violations, price mismatch, and taking-side mismatch.

Official semantics: Binance USD-M aggregate trades combine market fills at the same price and taking side within 100ms. See https://developers.binance.info/en/docs/catalog/core-trading-derivatives-trading-usd-s-m-futures/api/rest-api/market-data and https://developers.binance.info/en/docs/catalog/core-trading-derivatives-trading-usd-s-m-futures/api/ws-streams/market.

## Interpretation boundary

A complete constituent reconstruction would directly support a daily archive-boundary explanation for these four exact samples. It would not establish a general rule for every symbol/date or assign a special trade type. No strategy, signal, profitability, or live-trading conclusion follows.

No API credentials or authenticated endpoints, live trading, funds, paid services, new dependencies, strategy changes, main, or stable runtime changes. Draft only; no merge.
