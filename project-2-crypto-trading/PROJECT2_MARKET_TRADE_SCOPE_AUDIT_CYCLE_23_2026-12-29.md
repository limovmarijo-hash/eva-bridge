# Project 2 — market-trade scope audit for the 29 uncovered BTC rows (cycle 23)

## Question

Can the 29 BTCUSDT raw-trade rows outside USD-M aggTrade ID ranges be classified as insurance-fund or ADL trades from the available public archive evidence?

## Source mapping

The Binance Public Data repository documents the USD-M Futures `trades` archive as data from `/fapi/v1/trades`, with six fields: trade ID, price, quantity, quote quantity, time, and `isBuyerMaker`. It documents the USD-M `aggTrades` archive as data from `/fapi/v1/aggTrades`, with aggregate ID, price, quantity, first/last trade IDs, timestamp, and buyer-maker flag.

Official references:
- Public archive mapping and schemas: https://github.com/binance/binance-public-data#data-information
- USDⓈ-M Futures REST market-data reference: https://developers.binance.info/en/docs/catalog/core-trading-derivatives-trading-usd-s-m-futures/api/rest-api/market-data
- USDⓈ-M Futures aggregate-trade stream definition: https://developers.binance.info/en/docs/catalog/core-trading-derivatives-trading-usd-s-m-futures/api/ws-streams/market

## Important scope correction

The current official REST documentation describes both the recent-trades endpoint and aggregate-trades endpoint as returning market trades only; it explicitly says insurance-fund and ADL trades are not returned / not aggregated.

Therefore, the mere fact that a raw row is absent from an aggTrade ID range is **not evidence** that it is an insurance-fund or ADL trade. The raw `trades` archive itself is sourced from a market-trades-only endpoint. The available six-column raw-trade schema contains no trade-type, liquidation, insurance-fund, or ADL classification field. The seven-column USD-M aggTrade schema likewise contains no such per-constituent classification.

The 29 rows remain unclassified. The established observation remains limited to archive crosswalk coverage: 29 BTCUSDT raw rows, all before the first aggregate range of their respective daily archive, on 2026-12-15 (1), 2026-12-21 (6), 2026-12-22 (1), and 2026-12-23 (21). The existing checks found no internal endpoint, price/side, base-quantity, or quote-quantity mismatch for the corresponding daily crosswalks.

## Research decision

- Do not label the rows ADL, insurance-fund, liquidation, missing data, or corruption.
- Do not infer a trade type from `isBuyerMaker`, timestamp, price, or ID position.
- Do not relax the explicit ID-range coverage gate.
- A future classification claim requires an independent authoritative source that explicitly labels the individual trade IDs or a documented endpoint/archive inclusion rule that can be applied to those exact records.
- Until such evidence exists, preserve the 29-row sample and keep the affected BTC research output marked as requiring review.

## Boundaries

Documentation/evidence audit only. Historical/PAPER-only. No API credentials, private endpoints, trading requests, live orders, funds, paid services, new dependencies, `main`, or stable runtime changes. Draft only; no merge.
