# Project 2 — strict Binance Spot aggTrade archive schema adapter (cycle 12)

## Starting state and gate

Project 2 remains historical/PAPER-only. The latest 30-day public USD-M archive reconciliation is PR #161, head 8c758e203d8b1d1646dd57ab6cb87c5029ee7abc. Its exact-head run verified the 30 consecutive available UTC days for BTCUSDT and SOLUSDT, 120 ZIP archives and 120 SHA-256 sidecars, and all 60 symbol/day raw-trades/Kline reconciliation reports.

That result proves source archive integrity and raw-trade/Kline volume reconciliation for the selected window. It does not provide L2 order-book depth, queue position, executable bid/ask, or strategy profitability. No market PnL or edge claim is made.

## Source audit

The Binance Public Data archive contracts are market-specific:
- **USD-M Futures aggTrades:** seven CSV columns — aggregate ID, price, quantity, first trade ID, last trade ID, timestamp, buyer-is-maker.
- **Spot aggTrades:** eight CSV columns — the same seven fields plus best-price-match.

The current USD-M Futures REST JSON schema is a separate contract and includes an additional `nq` field. It must not be conflated with either archive CSV shape.

Official source: https://github.com/binance/binance-public-data

## Isolated cycle-12 change

Added v5 as a **Spot archive CSV-only** adapter, requiring exactly eight columns:
- parses all ID fields as nonnegative integer CSV strings;
- validates first underlying trade ID does not exceed last;
- requires finite positive Decimal price and quantity;
- requires both boolean fields to be literal true/false;
- requires explicit timestamp unit and converts to microseconds;
- retains all eight parsed fields in an immutable BinanceAggTrade record;
- converts validated rows into the existing v4 Trade/CausalTradeTape types, preserving the existing strict pre-cutoff causal window and increasing aggregate-ID checks.

Do not use v5 for USD-M Futures archive rows or USD-M REST JSON. The market-specific v6 adapter in PR #175 requires an explicit `market_type` and implements seven-column UM archive CSV and eight-column Spot archive CSV separately.

Synthetic tests cover missing/extra columns, malformed IDs and flags, reversed underlying-ID ranges, invalid numeric values, timestamp-unit requirements, signed buyer-maker interpretation, and full-tape identity/order validation. The existing v4 runtime logic remains unchanged.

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

## Exact-head verification — 2026-12-29

Final code/test head: f012ac4ecdc484c0d7ca4567140bd565f515b298. GitHub Actions run [52446596365](https://github.com/limovmarijo-hash/eva-bridge/actions/runs/52446596365).

- All six required CI jobs passed: Python 3.10, 3.11, 3.12, 3.13, 3.14, and Windows path guard.
- Existing raw-trades/Kline reconciler suite: 25 tests passed on Python 3.13 and Windows (one platform-specific skip in the Python run).
- Repaired v4 causal-flow suite: 10/10 passed on Python 3.13 and Windows.
- New v5 strict schema suite: 13/13 passed on Python 3.13 and Windows.
- The 30-day real-archive job was intentionally skipped for this branch; it was already independently verified on PR #161 and was not needed for this synthetic schema change.

This is exact-head software verification, not a market backtest or profitability result. No L2 data, strategy PnL, or edge evidence was generated.
