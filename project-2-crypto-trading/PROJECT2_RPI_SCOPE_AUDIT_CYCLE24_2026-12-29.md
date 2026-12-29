# Project 2 — RPI scope audit for the 29 uncovered BTCUSDT raw-trade rows (cycle 24)

Date: 2026-12-29
Scope: official-source documentation audit only; historical/PAPER research.

## Question

Could the 29 BTCUSDT raw-trade records outside the USD-M aggTrade ID ranges be identified as Retail Price Improvement (RPI) trades, or explained by RPI's treatment in public market-data endpoints?

## Official-source findings

1. Binance's RPI FAQ, published 2025-11-17 and updated 2026-01-05, explicitly states:
   - `GET /fapi/v1/trades` adds the boolean response field `IsRPITrade`.
   - `GET /fapi/v1/historicalTrades` adds the same field.
   - `GET /fapi/v1/aggTrades` aggregates RPI trades but does not attach a special RPI tag.
   - RPI trade volume is counted, aggregated, and published in market data such as K-lines and volume.
   - Source: https://www.binance.com/en/support/faq/detail/92c83c53173947c4a44f9a7277c3b9ce

2. Binance's official Public Data README maps USD-M Futures `trades` archives to `/fapi/v1/trades` and lists exactly six archived columns: trade ID, price, quantity, quote quantity, time, and buyer-maker flag. It maps `aggTrades` archives to `/fapi/v1/aggTrades` and lists seven columns, with first/last underlying trade IDs. Neither published archive schema contains an RPI classification field.
   - Source: https://github.com/binance/binance-public-data#data-information

3. Binance's USD-M change log records the addition of `IsRPITrade` to the REST recent/old trades responses in November 2025. It separately records a later `nq` field for the `<symbol>@aggTrade` WebSocket stream, described as normal-order aggregated volume excluding RPI quantity. That WebSocket field must not be assumed to exist in the daily REST-derived archive schema.
   - Source: https://developers.binance.com/zh-CN/docs/products/derivatives-trading-coin-futures/change-log

## Interpretation

- RPI is a real and relevant market-data category that the earlier raw archive schema cannot label per row.
- However, Binance explicitly says RPI trades are included in `/fapi/v1/aggTrades`; RPI therefore is **not** a defensible explanation for a raw trade ID being outside all published aggregate first/last ID ranges.
- The absence of `IsRPITrade` from the archived six-column schema prevents per-row RPI classification from that archive alone. It does not turn uncovered IDs into RPI rows.
- The 29 records remain unclassified. Do not label them RPI, ADL, insurance-fund trades, liquidation, missing data, or corruption without an authoritative exact-ID rule or independent record-level evidence.
- Preserve the explicit ID-range coverage gate and review state. Do not infer classification from buyer-maker, timestamp, price, quantity, or ID position.

## Next evidence gate

A classification requires either:
- an authoritative source that labels these exact trade IDs, or
- a documented, applicable endpoint/archive rule explaining why these exact IDs can be present in raw trades but absent from the daily aggTrades ID ranges.

The RPI FAQ closes one plausible hypothesis but does not explain the 29-row gap.

## Boundaries

Documentation/evidence audit only. Historical/PAPER-only. No API credentials, authenticated or private API calls, live orders, funds, paid services, new dependencies, strategy changes, `main`, or stable runtime changes. Draft only; no merge.
