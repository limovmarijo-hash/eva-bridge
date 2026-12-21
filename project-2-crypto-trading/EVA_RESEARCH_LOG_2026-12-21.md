# EVA Crypto Research Log — 2026-12-21

## Prior-artifact audit

Fetched the current public Project 2 context, the 2026-12-19 research log, and the complete source and test file for `eva_funding_fill_replay_v1.py` / `test_eva_funding_fill_replay_v1.py` from the default branch.

- `PROJECT2_CONTEXT.md` blob SHA: `bf39454fcf692e2fbc377292773c05ea1ecc66f8`.
- `EVA_RESEARCH_LOG_2026-12-19.md` blob SHA: `3ecf36565dded2ff87048f16946c925c878fa142`.
- Funding fill replay v1 source SHA: `1472e7dc5659a7815475b118ea8d244d76f6fbc7`.
- Funding fill replay v1 test SHA: `57b31c10e9caa2a145980229e714e5f4bce276b3`.

The replay source was inspected in full. Its intended event-sourced structure is materially better than the prior snapshot resolver, but it remains a software accounting helper, not evidence that real venue fill/settlement ordering has been captured correctly. It requires explicit initial positions, and sequence numbers are only used to order fills sharing a millisecond; they do not establish ordering relative to a settlement event.

### Additional code-audit issue (not patched)

The source uses absolute floating-point tolerances in two places:
- positions with `abs(qty) < 1e-12` are silently rounded to zero;
- reduce-only validation permits an excess close up to `1e-12`.

For very small-quantity instruments or positions, this can erase a legitimate residual or permit a tiny sign reversal. The safe fix is instrument-aware quantity-step/tick precision (or Decimal/integer lot units), not a universal epsilon. This is a concrete audit finding; no code was modified and no claim is made that the existing 14 tests cover this edge case.

## New research: public trader histories and their limits

Reviewed the current official Hyperliquid Info API documentation and historical-data documentation.

**Verified from official documentation**
- `userFills` returns at most 2,000 most recent fills.
- `userFillsByTime` returns at most 2,000 fills per response and exposes only the 10,000 most recent fills for an account.
- The API exposes account-level fills, historical orders, funding and portfolio/account-value history; it is not a public market-wide historical trade tape.
- The official historical-data page says market data is uploaded to the `hyperliquid-archive` S3 bucket approximately monthly, with no guarantee of timely updates or complete coverage. It identifies L2 book snapshots in `market_data` and asset contexts in `asset_ctxs`; it also warns that requester transfer costs apply.

Sources:
- https://hyperliquid.gitbook.io/Hyperliquid-docs/for-developers/api/info-endpoint
- https://www.hyperliquiddocs.io/historical-data.html

**Research implication**
Hyperliquid account fills can support a carefully bounded audit of a *known public wallet*, including fee and closed-PnL fields, but the 10,000-fill cap, TWAP-specific endpoint distinction, sub-account/master-account identity and incomplete historical market archive all matter. A short leaderboard snapshot or a wallet's recent realized PnL is not a verified long-run track record. Account-value/portfolio history and non-funding ledger movements must be reconciled with fills and funding before performance can be interpreted; deposits, withdrawals, transfers and subaccounts can otherwise distort apparent returns. A single wallet's fills also cannot establish a replicable strategy or executable copy fills for a follower.

**Evidence classification**
- Verified fact: the documented API caps and available account-level fields above.
- Plausible inference: publicly visible fills plus account history can help reconstruct a trader's observed execution style, but only for the available history and with careful ledger reconciliation.
- Not established: that any leaderboard wallet has persistent skill, positive risk-adjusted returns after all costs, or a strategy transferable to our latency/fee tier. No wallet was selected or performance claim made in this run.

A separate 2026 SSRN working paper studies BTC perpetual passive-buy adverse selection using Binance L2 snapshots and aggregate trades. It is a useful candidate mechanism for M1, but is a working paper rather than a verified professional track record and does not replace independent replication:
https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6693260

## Data acquisition and execution status

No exchange dataset was downloaded in this run. No Hyperliquid wallet was queried; no wallet address was supplied by the existing audited artifacts as a verified target. No Binance Vision archive was downloaded, no checksum verified, and no market backtest, order-book replay, markout or PnL calculation was performed. Web research was used only to verify documentation and discover the data limitations above.

## Research decisions / next falsification gates

1. Preserve H1 (aggressive signed flow), M1 (passive liquidity/adverse selection), and F1 (funding/basis) as separate hypotheses.
2. Before using funding fill replay v1 for small positions, replace universal float epsilon handling with instrument quantity-step-aware arithmetic and add tests for sub-1e-12 residuals and tiny reduce-only over-closes.
3. For systematic copy-trading, only select a public wallet after a defensible evidence screen. Reconstruct fills, fees, funding, account-value series and non-funding ledger movements; identify master/subaccount relationships; account for API history caps and missing TWAP fills. Do not rank wallets by a short PnL screenshot or leaderboard window.
4. Keep Binance trade-tape research distinct from L2 research. Public aggTrades can support signed aggressive-flow markouts, but cannot supply queue position, microprice, OFI or passive fill probability.
5. The immediate market-data gate remains a checksum-verified BTCUSDT/SOLUSDT USD-M aggTrades sample, with exact UTC coverage, timestamp units and ID continuity recorded. L2-dependent claims remain blocked until a valid L2 archive is obtained and its sequence continuity audited.

## Status

No new market data or PnL result. No strategy is validated or declared profitable. No existing experiment was overwritten. PAPER/historical research only; no live orders, funded activity or trading API secrets.
