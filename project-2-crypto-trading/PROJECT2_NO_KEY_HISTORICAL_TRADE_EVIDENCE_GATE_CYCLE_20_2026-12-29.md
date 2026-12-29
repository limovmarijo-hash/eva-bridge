# Project 2 — no-key historical trade evidence gate (cycle 20)

## Finding carried forward

Cycle 18 verified 29 BTCUSDT raw-trade archive rows outside the fourteen-day USD-M aggTrade ID ranges. All were before the first aggregate range of their daily archive. Cycle 19 established that the archived raw/aggregate schemas omit the fields needed to infer an RPI classification and that the old-trades lookup exposes `isRPITrade` but requires an API key.

## Independent endpoint-selection audit — 2026-12-29

The current official USD-M Futures Market Data reference distinguishes three routes:

1. **Recent Trades List — `GET /fapi/v1/trades`:** public market-data endpoint. Its documented query parameters are only `symbol` and `limit` (maximum 1,000); it does not expose `fromId`, `startTime`, or `endTime`. It returns `isRPITrade` in the current response schema, but only the most recent trades can be requested. It cannot target the 29 historical IDs from the December 15, 21, 22 and 23 archives.
2. **Old Trades Lookup — `GET /fapi/v1/historicalTrades`:** supports `fromId` and returns `isRPITrade`, but requires the `X-MBX-APIKEY` header and only supports the latest one month. It is the only documented exact-ID market-data route among these endpoints that could address the archived rows while they remain in that availability window.
3. **Compressed/Aggregate Trades — `GET /fapi/v1/aggTrades`:** supports `fromId`, but only within the latest 48 hours. RPI orders are aggregated without a distinguishing tag; the live API response includes `nq`, which is absent from the public seven-column archive.

Official source: https://developers.binance.info/en/docs/catalog/core-trading-derivatives-trading-usd-s-m-futures/api/rest-api/market-data

## Decision

There is no documented unauthenticated endpoint in this set that can retrieve the exact historical raw trade IDs with their RPI marker. Do not try to reconstruct the missing marker from public archives, timestamps, prices, aggregate ranges, or current recent trades.

The next evidence gate remains a bounded, read-only `historicalTrades` query using an already-authorized credential held outside GitHub and logs. If that evidence is unavailable, keep all 29 rows unclassified. Missing rows from the historical endpoint must not be relabelled as insurance-fund or ADL trades: the endpoint explicitly returns only market trades.

## Boundaries

Documentation-only audit. No API request, credential, secret, trading permission, live order, real funds, strategy modification, paid service, new dependency, `main` change, or stable runtime change. Draft only; no merge.
