# Project 2 — Binance raw/aggregate schema audit (cycle 19)

## Finding carried forward

Cycle 18 exposed all 29 BTCUSDT raw-trade archive rows outside the fourteen-day aggTrade ID ranges. They occurred on 2026-12-15 (1), 2026-12-21 (6), 2026-12-22 (1), and 2026-12-23 (21), all before the first aggregate range of their daily archive. The cycle-18 exact-head push and pull-request workflows both completed with all seven applicable jobs successful, including the focused four-day archive/sample job.

The rows remain unclassified. This cycle checks the current official Binance documentation for a supported classification path without accessing credentials or changing the diagnostic.

## Official schema findings — checked 2026-12-29

1. Binance's public-data repository says USD-M `trades` archive files come from `/fapi/v1/trades` and contain six columns: trade ID, price, quantity, quote quantity, time, and buyer-maker flag. The published USD-M `aggTrades` archive has seven columns and no RPI-specific quantity field.
2. The current USD-M REST documentation for `GET /fapi/v1/trades` describes an `isRPITrade` boolean in the response. The `GET /fapi/v1/historicalTrades` response also documents `isRPITrade`, but requires an `X-MBX-APIKEY` header and supports only the latest one month.
3. The current `GET /fapi/v1/aggTrades` API response documents `q` as aggregate quantity and `nq` as normal quantity excluding trades involving RPI orders. The documentation says RPI orders are aggregated without a special distinguishing tag in the aggregate stream; insurance-fund and ADL trades are not aggregated.
4. The `/fapi/v1/aggTrades` REST endpoint only supports the most recent 48 hours. It cannot independently retrieve the 2026-12-15/21/22/23 aggregate rows on the 2026-12-29 audit date.

Official references:
- https://developers.binance.info/en/docs/catalog/core-trading-derivatives-trading-usd-s-m-futures/api/rest-api/market-data
- https://github.com/binance/binance-public-data

## Interpretation

- The six-column raw archive cannot itself distinguish RPI trades because it omits `isRPITrade`.
- The seven-column public aggregate archive cannot reproduce the API's RPI split because it omits `nq`.
- The current historical-trades API offers an RPI marker for the relevant one-month window, but access requires an API key. No API key was requested, handled, stored, or added to GitHub.
- The API documentation says historical-trade responses contain only market trades; it explicitly excludes insurance-fund and ADL trades. Therefore a missing ID from that endpoint would not, by itself, prove which special trade type it was.
- No conclusion is made that any of the 29 rows are RPI, insurance-fund, ADL, missing data, corruption, or an execution opportunity.

## Next evidence gate

If an already-authorized, locally protected API credential is available in a future supervised environment, a bounded read-only comparison could query the 29 exact IDs through `/fapi/v1/historicalTrades`, preserve `isRPITrade`, and compare returned identity/price/quantity/time fields. Keep credentials outside GitHub and logs. Without that evidence, retain the rows as unclassified and do not infer their type.

No API calls requiring credentials were made in this cycle. No live trading, funds, strategy changes, paid services, new dependencies, or changes to `main`/stable runtime. Draft only; no merge.
