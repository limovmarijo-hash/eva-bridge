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

## Real USD-M archive smoke — 2026-12-26

The new streaming validator ran against the actual Binance Vision USD-M daily aggTrades ZIPs after verifying each SHA-256 sidecar and ZIP CRC. Every row in both archives parsed successfully using the seven-column UM archive contract:

| Symbol | Rows | First aggregate ID | Last aggregate ID | SHA-256 |
|---|---:|---:|---:|---|
| BTCUSDT | 1,218,245 | 3,653,681,533 | 3,654,899,777 | `15ad900ffb6b22607ac35e236968b95f3340c5ae0b019cfa958f90fc522605c7` |
| SOLUSDT | 141,934 | 1,125,288,251 | 1,125,430,184 | `680add4c11642b1bb714227e4597e499baab4b0af1275f70a9747c018ca8dc73` |

Both archives contained one CSV header row. The validator checked every record, strictly increasing aggregate IDs, and nondecreasing timestamps without materializing the full tape.

## Boundaries

This corrects the source contract only. It does not claim that v5 was used on the 30-day USD-M archive run, does not alter any market data or prior reconciliation result, and does not produce a backtest or PnL. Historical/PAPER only; no credentials, live orders, funds, paid services, new dependencies, or changes to main. PR remains Draft pending exact-head CI.
