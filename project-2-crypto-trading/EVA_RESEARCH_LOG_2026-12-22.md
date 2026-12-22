# EVA Crypto Research Log — 2026-12-22

## Prior-artifact audit

Read the current `PROJECT2_CONTEXT.md`, `EVA_RESEARCH_LOG_2026-12-21.md`, `eva_funding_fill_replay_v1.py`, and `eva_settled_funding_ledger_v2.py` from the default branch before selecting today's work.

- Current context blob SHA at start of this run: `f686ce392e554d25572f886d9d896a9e99e4e0c4`.
- 2026-12-21 log blob SHA: `16f1ccde752c2de01a5f192412aa3a7189dbe82d`.
- Funding replay v1 blob SHA: `1472e7dc5659a7815475b118ea8d244d76f6fbc7`.
- Funding ledger v2 blob SHA: `fbc0f625e572611dd5444fedd90711a9d16496d8`.

Confirmed source-level issue remains in funding replay v1: universal float epsilon `1e-12` can erase small legitimate residuals and permit a tiny reduce-only over-close. No patch was made today; v1 is preserved and should not be silently treated as precision-safe. The previous 14 tests are not evidence that these precision boundaries are covered.

## New source verification — 2026-12-22

### Binance USD-M historical aggTrades

Read the current official Binance public-data README and USD-M Futures REST market-data documentation.

**Verified facts**
- USD-M futures aggTrades archives contain aggregate trade ID, price, quantity, first and last underlying trade IDs, timestamp, and `buyer-maker` boolean.
- The USD-M REST `/fapi/v1/aggTrades` endpoint only serves the most recent 48 hours; time-bounded requests must span less than one hour. Therefore it is not an adequate source for multi-month history.
- The official public-data repository documents daily/monthly archive downloads and a downloader option to fetch checksum files.
- Binance aggTrades `m=true` means buyer was maker, hence the aggressive side was seller; `m=false` means aggressive buyer. This permits signed aggressive trade flow, but does not reveal resting queue state, full L2 OFI, microprice, or passive fill probability.
- Do not infer the timestamp-unit rule for Spot from Futures. The README's explicit microsecond note applies to Spot data from 2025-01-01 onward; USD-M futures sample schema remains millisecond timestamps. Parser must be market-type-specific.

Sources:
- https://github.com/binance/binance-public-data/blob/master/README.md
- https://developers.binance.info/en/docs/catalog/core-trading-derivatives-trading-usd-s-m-futures/api/rest-api/market-data
- https://github.com/binance/binance-public-data/tree/master/python

### Hyperliquid public trader-history constraints

Rechecked the official Info API documentation.

**Verified facts**
- `userFills` returns at most 2,000 most recent fills.
- `userFillsByTime` returns at most 2,000 per response and exposes only the 10,000 most recent fills for an account.
- This is account-specific execution history, not a complete market-wide trade tape.
- A public wallet's fills alone do not prove account-level return: funding, fees, deposits/withdrawals/transfers, subaccounts, account value, and possible TWAP-specific records need reconciliation.

Sources:
- https://hyperliquid.gitbook.io/Hyperliquid-docs/for-developers/api/info-endpoint
- https://www.hyperliquiddocs.io/for-developers/api/info-endpoint.html

## Research decisions

1. Preserve H1, M1, F1, TICK, RISING, MICRO MOVEMENT, and copy-trading as distinct tracks. Do not conflate signed aggressive flow from aggTrades with L2 OFI or microprice.
2. Binance USD-M aggTrades are the best immediately specified public-data route for a reproducible H1 signed-flow experiment. The next valid data intake should download a small, fixed BTCUSDT and SOLUSDT date sample from the official USD-M daily archive, fetch matching checksum files, verify SHA-256, then record row count, first/last timestamp, first/last aggregate ID, duplicate IDs, timestamp gaps, malformed rows, and exact UTC coverage before any signal analysis.
3. The first H1 study should use signed quote notional (buy-aggressor positive, sell-aggressor negative) in trailing event/time windows, then measure forward mid/last-trade markouts at predeclared horizons. Since aggTrades lack contemporaneous bid/ask, last-trade markouts are diagnostic only; execution profitability must wait for synchronized quote/L2 data. Report both raw and cost-threshold-adjusted markouts, without pretending a trade-price proxy is an executable fill.
4. For Hyperliquid copy-trading, require a predeclared public-wallet selection rule and enough history to reconcile fills, funding and account-value changes. The 10,000-fill cap is a hard provenance limitation; do not select a wallet solely because it is currently on a leaderboard.
5. The float precision issue in funding replay v1 is a concrete future engineering task: use instrument-aware integer lot units or Decimal arithmetic with explicit lot-size metadata. Preserve v1 and add a new version plus regression tests rather than changing historical results.

## Execution and result status

No exchange archive was downloaded in this run. No checksum was verified, no wallet was queried, and no market backtest, order-book replay, markout, or PnL calculation was performed. The runtime did not provide an exchange-data download/compute session in this run; the web retrieval was used to verify current official documentation only.

This is a documentation/provenance result, not a market result. No strategy is validated or declared profitable. All work remains historical/PAPER research only; no live orders, funded activity, or trading API secrets.
