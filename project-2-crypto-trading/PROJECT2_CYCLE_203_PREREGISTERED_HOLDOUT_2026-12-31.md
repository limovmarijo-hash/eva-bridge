# Project 2 — cycle 203: pre-registered three-day holdout

## Registration before running the holdout

This independent validation window is fixed before inspecting its markout results.

- Holdout dates (UTC): **2026-12-21 through 2026-12-23**.
- Instrument and venue: Bybit BTCUSDT linear public trade and L2 archive.
- Horizons: 1,000 ms, 5,000 ms and 30,000 ms.
- Event-time rule: first subsequently applied book event whose matching-engine CTS is at or after the horizon deadline.
- Exit-side quote: future visible best bid for Buy aggressors; future visible best ask for Sell aggressors.
- Pooling: sums divided by resolved trade counts; never an unweighted mean of daily means.
- Assumed cost scenario: 24 bps round trip (10 bps taker fee + 2 bps slippage per side).
- No parameter changes, strategy tuning, or threshold selection based on holdout outcomes.

## Fixed evaluation gates

1. All archive integrity, symbol, sequence, snapshot, CTS and cross-day chronology checks must pass. Any failed daily gate means `REVIEW_REQUIRED`.
2. Report resolved/considered counts and coverage for every horizon and side; do not silently drop unresolved end-of-window observations.
3. Report gross and assumed-cost-adjusted markouts separately.
4. Compare the holdout descriptively with the earlier 2026-12-18 to 2026-12-20 study. This comparison is not a strategy backtest.
5. Under the fixed 24 bps scenario, average gross markouts below 24 bps do not support a positive average net markout. Even a larger proxy markout would still require an execution/queue/impact model before any strategy claim.

## Interpretation boundary

The statistic is an observed trade-print to future visible top-of-book quote diagnostic. It is not a guaranteed entry or exit fill, realized PnL, queue model, market-impact estimate, or profitability result. The sample is restricted to public historical data and PAPER research.

## Verification

The exact-head CI workflow runs the existing unit suite on Python 3.10–3.14 and Windows before downloading and auditing the holdout. Results and artifact digest are to be appended only after the workflow completes.

No live orders, accounts, API credentials, paid data, dependencies, or local runtime changes. This PR remains Draft and unmerged, stacked on cycle 202 (#672), not `main`.
