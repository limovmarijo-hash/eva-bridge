# EVA Crypto Research Log — 2026-12-15

## Prior-artifact audit
Read the current `PROJECT2_CONTEXT.md`, the full 2026-12-14 research log, the funding carry break-even calculator and its tests, and Bybit replay guard v7. The earlier TICK results remain excluded: v1.1 boundary leakage; v1.0 short holdout/open positions/target selection; v1.4 malformed aggressor flags, non-positive values, unsorted input and base-volume rather than quote-notional imbalance. The funding break-even v1 is arithmetic only, not a simulator. Guard v7 remains an identity wrapper over v6/v5 and retains float price keys/bounded depth; its tests were authored but not executed.

## New verified API facts
- Binance USD-M Futures `GET /fapi/v1/fundingRate` returns historical funding rate records including `fundingTime`, `fundingRate`, and the associated `markPrice`; the official documentation states results are ascending and supports start/end time and up to 1000 records per request.
- Bybit `GET /v5/market/funding/history` returns `fundingRateTimestamp` and `fundingRate`; the official docs say the interval varies by symbol and recommend checking instrument information. It returns up to 200 records per request.
Sources: https://developers.binance.info/en/docs/catalog/core-trading-derivatives-trading-usd-s-m-futures/api/rest-api/market-data and https://bybit-exchange.github.io/docs/v5/market/history-fund-rate

## Concrete methodological improvement: per-leg settlement ledger
Added `eva_settled_funding_ledger_v1.py` and `test_eva_settled_funding_ledger_v1.py`. Funding is booked separately for each venue, symbol and actual settlement timestamp using signed position direction. Different venue settlement schedules are retained as separate cashflows; the code does not interpolate, annualize, or pretend unequal timestamps are a synchronized funding differential. Duplicate venue/symbol settlements, unsupported symbols, invalid timestamps/intervals/marks, non-finite rates and invalid notionals are rejected. Execution costs are deducted separately from realized funding cashflows.

The seven deterministic unit tests were executed in the available Python runtime and all passed. These tests validate arithmetic and input guards only; they are not exchange-data integration tests or evidence of strategy profitability.

## Important limitation / data acquisition
Attempted to open the official public funding-history REST endpoints for BTCUSDT on Binance and Bybit through the available retrieval path; both endpoint requests were inaccessible. No raw funding records were obtained, so no BTC/SOL coverage, cross-venue join, settled-cashflow backtest, basis markout, or PnL is claimed. This is a retrieval-layer limitation, not evidence that the exchanges' APIs are unavailable to normal clients.

## F1 research decision
Use actual per-venue settled cashflows, not displayed current/forecast rates. Before any F1 ranking, require matching linear contract specifications, funding settlement timestamps, mark/index prices, fee tiers, executable entry/exit bid/ask and basis path. If settlement schedules differ, account for each cashflow at its actual timestamp. Model unmatched-leg execution and forced unwind, and include basis PnL and collateral/margin constraints. Test BTCUSDT and SOLUSDT separately. The prior 20 bp example remains a sensitivity illustration, not a BTC/SOL observed opportunity.

## Next falsification gate
Acquire at least six months of timestamped settled funding history from Binance and Bybit for BTCUSDT and SOLUSDT, plus synchronized mark/index and executable top-of-book histories. Publish per-source coverage, gaps, duplicated settlements, interval changes and symbol metadata. Replay only positions established before each settlement timestamp; deduct four-leg execution costs and stress costs at 1.5x. Reject if lower confidence bound of net PnL is non-positive or basis drawdown/margin risk dominates funding income. Keep F1 separate from H1 and M1.
