# Project 2 — market-specific Binance aggTrade schema correction (cycle 13)

## Independent source audit

Cycle 12 introduced an exact eight-column parser and described it as the Binance aggTrade schema. That description is not correct for the current Project 2 USD-M Futures data path.

The official Binance Public Data README distinguishes the schemas:
- USD-M Futures aggTrades: **seven columns** — aggregate ID, price, quantity, first trade ID, last trade ID, timestamp, buyer-is-maker.
- Spot aggTrades: **eight columns** — the same seven fields plus best-price-match.

The current USD-M Futures REST documentation is a separate contract: it includes an additional `nq` (normal quantity excluding RPI) field. Therefore the REST payload must not be conflated with the archive CSV schema. This v6 parser is explicitly for Binance Vision archive CSV rows only; it does not parse REST JSON. Sources:
- https://github.com/binance/binance-public-data
- https://developers.binance.me/en/docs/catalog/core-trading-derivatives-trading-usd-s-m-futures/api/rest-api/market-data

## Isolated cycle-13 correction

Added a separate v6 adapter with explicit `market_type`:
- `um` requires exactly seven fields and records `best_match=None`.
- `spot` requires exactly eight fields and strictly parses best-match.
- Both paths validate integer IDs, ordered first/last ID within each row, finite positive Decimal price/quantity, literal boolean values, and explicit timestamp units.
- Both paths convert into the existing v4 causal tape without modifying v4 or v5.

Synthetic regressions cover both accepted schemas and cross-market column-count rejection, invalid values, timestamp-unit requirements, market identity, and causal aggregate-ID ordering.

## Boundaries

This corrects the source contract only. It does not claim that v5 was used on the 30-day USD-M archive run, does not alter any market data or prior reconciliation result, and does not produce a backtest or PnL. Historical/PAPER only; no credentials, live orders, funds, paid services, new dependencies, or changes to main. PR remains Draft pending exact-head CI.
