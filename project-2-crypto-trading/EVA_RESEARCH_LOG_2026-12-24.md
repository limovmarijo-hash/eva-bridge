# EVA Crypto Research Log — 2026-12-24

## Prior-artifact audit

Before today's changes, re-read:
- `PROJECT2_CONTEXT.md` (current default-branch content; blob SHA `5f34c64b0899468d9f78cb098ab6e3f3a4eaeadb`);
- `EVA_RESEARCH_LOG_2026-12-23.md` (blob SHA `2be431f7a3a73cf5e4d9e5ee572ec31b9056c308`);
- `eva_funding_fill_replay_v1.py` (blob SHA `1472e7dc5659a7815475b118ea8d244d76f6fbc7`);
- `test_eva_funding_fill_replay_v1.py` (blob SHA `57b31c10e9caa2a145980229e714e5f4bce276b3`);
- `eva_settled_funding_ledger_v2.py` (blob SHA `fbc0f625e572611dd5444fedd90711a9d16496d8`).

Preserved all v1 artifacts. Reconfirmed that v1 uses binary floats, zeros residual quantities below 1e-12, and allows a reduce-only over-close up to 1e-12. Its 14 prior tests do not test those precision boundaries.

## Concrete engineering work: Decimal funding replay v2

Created separate `eva_funding_fill_replay_v2.py` and `test_eva_funding_fill_replay_v2.py`.

Changes:
- requires Decimal or decimal strings; rejects floats and booleans rather than silently accepting binary approximations;
- requires an explicit per-venue/per-symbol quantity step;
- validates initial quantities and fill deltas as exact multiples of that step;
- removes the universal epsilon and enforces exact reduce-only non-reversal;
- retains the existing chronological replay contract, duplicate-event rejection, future-fill exclusion, and same-millisecond settlement ambiguity rejection;
- computes linear-contract funding cashflow using Decimal arithmetic.

Local validation: 13/13 unittest cases passed; Python compilation passed. The tests cover a 1e-13 residual, a reduce-only over-close of 1e-13, exact closure, lot-step enforcement, float/bool rejection, long/short funding signs, negative funding, future-fill exclusion, duplicate fills and settlement-time ties.

Scope limitation: this is an accounting arithmetic module, not proof of complete exchange fill capture, event ordering, correct instrument metadata, exact mark provenance, or profitable funding/basis trading. It currently handles linear base-quantity contracts only; inverse contracts and venue-specific position modes are not implemented. Instrument quantity-step metadata must be sourced from the venue's instrument specification at the historical date, not guessed from current settings.

## Fresh literature review: short-horizon crypto microstructure

Reviewed the 2026 preprint **“Explainable Patterns in Cryptocurrency Microstructure”** by Bartosz Bieganowski and Robert Ślepaczuk, arXiv:2602.00776:
https://arxiv.org/abs/2602.00776

The authors report Binance Futures perpetual order-book/trade features at 1-second frequency for BTC, LTC, ETC, ENJ and ROSE from 2022-01-01 to 2025-10-12. Their reported feature analysis finds recurring importance for order-flow imbalance, spreads and VWAP-to-mid deviations. Their strategy section uses a 3-second mid-return forecast, top-of-book taker prices, unfavorable-side inventory marking, and a maker model with trade-through/queue assumptions. They explicitly state latency is not modelled in the taker simulation.

Important critical reading:
- The authors report no statistically significant taker outperformance versus buy-and-hold for BTC or LTC in their own Table 4; maker p-values exceed 0.05 for all five assets. Only ETC, ENJ and ROSE taker tests show p<0.05 in that table.
- The large ROSE taker result is described as materially affected by the October 10, 2025 extreme event.
- The preprint itself acknowledges that latency, network jitter and queue dynamics are difficult to simulate and says latency is not explicitly modelled.
- Consequently this is useful hypothesis/method evidence, not independently audited proof of a robust, transferable BTC/SOL strategy. The feature families justify testing H1; the weaker BTC significance and missing latency argue against copying headline profitability claims. Multiple asset tests also warrant a multiple-testing correction before treating isolated p-values as confirmatory.

## Current official-source recheck

Binance's official public-data README confirms:
- USD-M futures aggTrades include aggregate ID, price, quantity, first/last trade IDs, timestamp and buyer-maker flag;
- daily/monthly public archives are provided, with a matching `.CHECKSUM` file;
- Spot timestamps from 2025 onward are microseconds, while the USD-M futures example is milliseconds. Parser timestamp rules must remain market-type-specific.
Official source: https://github.com/binance/binance-public-data

Hyperliquid's current Info API documentation confirms:
- `userFills`: up to 2,000 most recent fills;
- `userFillsByTime`: up to 2,000 per response and only the 10,000 most recent fills available;
- time-range queries generally paginate using the last returned timestamp, and the documentation notes 500 elements or distinct blocks for time-range responses.
Official source: https://hyperliquid.gitbook.io/Hyperliquid-docs/for-developers/api/info-endpoint

This supports the previous wallet-history truncation warning. A public wallet cannot be judged from fills alone; funding, non-funding ledger updates, portfolio/account-value history, subaccounts and TWAP slices remain necessary where available.

## Data retrieval attempt

Attempted the expected Binance USD-M daily aggTrades ZIP and checksum URLs for BTCUSDT and SOLUSDT for 2026-12-23. The web retrieval layer returned inaccessible/internal-error responses for all four exact URLs. A direct container request also failed at DNS resolution (`Temporary failure in name resolution`). No bytes were downloaded; no checksum, row count, timestamp coverage, IDs, gaps or duplicates were verified. No H1 markout or market backtest was run. This is an observed runtime/network failure, not evidence that Binance's archive is offline.

## Strategy status and next gates

- TICK/RISING/MICRO MOVEMENT/H1/M1/F1/copy-trading remain distinct.
- TICK price-only uptick/fixed-target results remain excluded as evidence of edge due to the documented boundary, open-position, holdout and execution-cost defects.
- H1 still needs checksum-verified trade data; aggTrades can support signed aggressive quote flow, not L2 OFI or microprice.
- M1 still needs synchronized, sequence-valid historical book events and realistic queue/fill/latency tests.
- F1 now has a precision-safer arithmetic implementation, but still needs verified settlement data, historical instrument lot metadata, complete fill history and mark provenance before PnL replay.
- Copy-trading still requires a predeclared wallet sampling rule and complete visible-ledger reconciliation; the Hyperliquid 10,000-fill cap is a material survivorship/truncation risk.

No strategy has demonstrated robust positive net expectancy after realistic costs and untouched out-of-sample validation. All work remains historical/PAPER only; no live orders, funded activity, trading credentials or spending.
