# EVA Crypto Research Log — 2026-12-23

## Prior-artifact audit

Read from the default branch before selecting today's work:
- `project-2-crypto-trading/PROJECT2_CONTEXT.md` — blob SHA `65cefd7cdee536588910f6a9bfd80df82fb7359d`
- `EVA_RESEARCH_LOG_2026-12-22.md` — blob SHA `2be431f7a3a73cf5e4d9e5ee572ec31b9056c308`
- `eva_funding_fill_replay_v1.py` — blob SHA `1472e7dc5659a7815475b118ea8d244d76f6fbc7`
- `test_eva_funding_fill_replay_v1.py` — blob SHA `57b31c10e9caa2a145980229e714e5f4bce276b3`

The v1 source confirms the known precision defect directly: all quantities and rates are binary floats; reduce-only permits `abs(delta) > abs(qty) + 1e-12`; and residuals with `abs(qty) < 1e-12` are silently set to zero. The 14 existing tests do not cover sub-`1e-12` positions or over-close amounts smaller than that tolerance. Preserve v1 and its historical results; do not use it as precision-safe accounting. A separate Decimal/instrument-lot v2 remains required.

## New official API verification — Hyperliquid

Rechecked the current public Info API documentation:
- `userFills`: up to 2,000 most recent fills.
- `userFillsByTime`: up to 2,000 per response and only the latest 10,000 fills are exposed for an account.
- `userFunding`: funding ledger entries over a requested time interval.
- `userNonFundingLedgerUpdates`: non-funding ledger entries, explicitly including deposits, transfers and withdrawals.
- `portfolio`: account-value and PnL history, including `allTime` and `perpAllTime` views.
- `subAccounts`: lists subaccounts and their clearinghouse state.

Official sources:
- https://hyperliquid.gitbook.io/Hyperliquid-docs/for-developers/api/info-endpoint
- https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/info-endpoint/perpetuals
- https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/rate-limits-and-user-limits

### Research implication: copy-trader verification protocol

The API provides more reconciliation material than fills alone. A defensible public-account study should, where publicly available, combine:
1. paginated fills with explicit time coverage and the 10,000-fill cap noted;
2. funding ledger;
3. non-funding ledger to identify deposits, withdrawals and transfers;
4. portfolio account-value/PnL history;
5. subaccount discovery and separate subaccount reconciliation;
6. historical orders and TWAP slice fills where the account used them.

Even this does not automatically prove complete beneficial ownership, off-platform assets, undisclosed wallets or a long audited track record. Treat account-level performance as provisionally attributable only after reconciling all visible ledgers and account value. Do not select wallets from a leaderboard after seeing returns; define a prospective inclusion rule and minimum history first. A 10,000-fill cap can truncate the history of high-turnover traders and create selection bias.

This improves the copy-trading audit design; it does not identify a proven profitable trader or reproduce a profitable strategy.

## Binance public-data source check and retrieval attempt

Rechecked the official Binance public-data repository. It documents USD-M Futures aggTrades fields: aggregate trade ID, price, quantity, first/last underlying trade IDs, timestamp, and buyer-maker flag. Daily/monthly public archives and checksum files are documented. For USD-M futures, buyer-maker true means the buyer was maker and the aggressive side was seller; false means aggressive buyer. These fields support signed aggressive trade flow, not historical L2 OFI, microprice, queue position or passive-fill probability.

Source:
- https://github.com/binance/binance-public-data

Attempted direct access to the expected BTCUSDT and SOLUSDT USD-M daily aggTrades archives and their checksum sidecars for 2026-12-22. The web retrieval layer returned an inaccessible/internal-error response for all four URLs; the container downloader also rejected the URL because it could not verify the exact archive URL through the retrieval layer. No archive bytes were obtained, no SHA-256 was checked, and no market data was analysed. This is a retrieval-layer failure in this run, not evidence that Binance's archive is offline.

## Decisions and next falsification gates

- Keep TICK, RISING, MICRO MOVEMENT, H1 signed aggressive flow, M1 order-book/market-making, F1 funding/basis, and public-account copy research as separate tracks.
- Existing TICK v1.x fixed-uptick/fixed-TP rows remain exploratory/non-evidence of edge because of boundary defects, open terminal positions, sparse trades, trade-price-only inputs and incomplete execution costs.
- Existing funding replay v1 is not precision-safe; preserve it and create a separately versioned Decimal implementation with explicit per-instrument quantity step/lot metadata and tests for tiny residuals and exact reduce-only limits.
- For H1, next acceptable input is a downloaded archive with verified SHA-256, recorded row count, first/last timestamps and IDs, duplicate/gap/malformed-row checks, symbol/venue identity and UTC coverage. Signed quote-notional markouts remain diagnostic until synchronized bid/ask/L2 is available.
- For M1, aggTrades are insufficient. Require synchronized order-book snapshots/deltas with sequence continuity before estimating OFI, microprice, queue/fill probability or adverse selection.
- For F1, reconcile actual settlement rows with Decimal position replay and venue-specific mark/settlement prices before adding basis PnL and execution costs.
- For public trader research, start with a pre-registered wallet sampling rule and reconcile fills, funding, non-funding ledger, portfolio, subaccounts and TWAP data; explicitly report truncation and unobserved external accounts.

## Execution status

No exchange dataset was downloaded. No checksum was verified. No wallet address was selected or queried. No new backtest, markout, walk-forward test or PnL calculation was run. This cycle produced a verified API/reproducibility finding and a source-level audit only.

No strategy is validated or declared profitable. All research remains historical/PAPER only: no live orders, funded activity, trading credentials or spending.
