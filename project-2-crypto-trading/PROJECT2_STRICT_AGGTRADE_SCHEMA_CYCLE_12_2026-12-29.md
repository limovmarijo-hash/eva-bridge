# Project 2 — strict Binance aggTrade schema adapter (cycle 12)

## Starting state and gate

Project 2 remains historical/PAPER-only. The latest 30-day public USD-M archive reconciliation is PR #161, head 8c758e203d8b1d1646dd57ab6cb87c5029ee7abc. Its exact-head run verified the 30 consecutive available UTC days for BTCUSDT and SOLUSDT, 120 ZIP archives and 120 SHA-256 sidecars, and all 60 symbol/day raw-trades/Kline reconciliation reports.

That result proves source archive integrity and raw-trade/Kline volume reconciliation for the selected window. It does not provide L2 order-book depth, queue position, executable bid/ask, or strategy profitability. No market PnL or edge claim is made.

## Source audit

The existing causal-flow v4 adapter validates price, quantity, buyer-maker, explicit timestamp units, and chronological aggregate IDs, but accepts at least seven fields and ignores the remaining Binance aggTrade columns. The official Binance aggTrades schema has eight columns:

1. aggregate trade ID
2. price
3. quantity
4. first underlying trade ID
5. last underlying trade ID
6. timestamp
7. buyer-is-maker flag
8. best-match flag

A seven-column row or an extra-column row must not be silently accepted as the official schema. First/last underlying trade IDs and the best-match flag must be parsed and validated even if the current signed-flow feature does not use them.

Official source: https://github.com/binance/binance-public-data

## Isolated cycle-12 change

Added a new v5 adapter without modifying v4:
- requires exactly eight columns;
- parses all ID fields as nonnegative integer CSV strings;
- validates first underlying trade ID does not exceed last;
- requires finite positive Decimal price and quantity;
- requires both boolean fields to be literal true/false;
- requires explicit timestamp unit and converts to microseconds;
- retains all eight parsed fields in an immutable BinanceAggTrade record;
- converts validated rows into the existing v4 Trade/CausalTradeTape types, preserving the existing strict pre-cutoff causal window and increasing aggregate-ID checks.

Synthetic tests cover missing/extra columns, malformed IDs and flags, reversed underlying-ID ranges, invalid numeric values, timestamp-unit requirements, signed buyer-maker interpretation, and full-tape identity/order validation. The existing v4 source and its tests remain unchanged.

## Boundaries and interpretation

- This PR adds an ingestion contract and synthetic software tests only.
- It does not download, store, or claim a new market dataset.
- It does not infer L2 OFI, microprice, spread, queue position, or maker fills from aggTrades.
- It does not implement strategy entries/exits, execution simulation, walk-forward performance, or PnL.
- The 30-day raw-trades/Kline verification remains a separate data-quality result.
- No live orders, funded activity, trading API keys, paid services, new external dependencies, or changes to main.
- Keep Draft until exact-head Python 3.10–3.14 and Windows test results are independently checked.

## Additional source audit finding — v4 import blocker

The first cycle-12 CI run compiled v5 but its test import failed because the default-branch v4 module began with a single quote instead of an opening triple-quoted docstring. A direct raw-file read confirmed that v4 was not importable from the current public default branch, despite an earlier research log describing synthetic v4 tests as passed.

This cycle applies only the one-character docstring delimiter correction to v4; its runtime logic is unchanged. The workflow now compiles and runs both v4 and v5 tests on Python 3.10–3.14 and Windows. This branch-local repair is not yet a change to main. Exact-head tests must confirm the repair and v5 suite before the PR can be considered stable.
