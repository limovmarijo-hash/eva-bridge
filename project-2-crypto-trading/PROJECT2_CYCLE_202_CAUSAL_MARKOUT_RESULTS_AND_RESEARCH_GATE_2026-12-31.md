# Project 2 — cycle 202: verified causal markout results and research gate

## Source and reproducibility

This checkpoint records the fresh three-day Bybit BTCUSDT event-time markout run from Project 2 cycle 201.

- Exact source head: `9ebfa5a2fe2babfeaeeb290817bc4465b0cf2f03`
- GitHub Actions run: `53049442974`
- Data-audit job: `three-day-data-audit`, completed successfully.
- Artifact: `bybit-btc-causal-markout-cycle201`
- Artifact SHA-256: `fbe93366b7940cc20806e88872aa302846ba07adbed658e20a10eed2675f2116`
- UTC data dates: 2026-12-18 through 2026-12-20.
- Overall result: `MULTI_DAY_TRADE_BOOK_MATCH_AUDIT_OK`; all daily checks and cross-day chronology passed.

The run processed 9,268,542 trade rows, 2,590,263 order-book messages and six snapshots. It reported zero invalid trade rows, zero snapshot update-ID gap events and 410 trades before the first book event (excluded from preceding-book markout eligibility). All reported horizon coverage and unresolved counts are retained in the artifact.

## Pooled causal markouts

Means below are pooled from sums and resolved-trade counts, not unweighted daily averages. Units are basis points (bps).

| Horizon | Side | Resolved / considered | Coverage | Gross mean | After assumed 24 bps |
|---|---|---:|---:|---:|---:|
| 1 s | Buy | 4,617,632 / 4,617,632 | 100.0000% | +0.6075 | -23.3925 |
| 1 s | Sell | 4,650,500 / 4,650,500 | 100.0000% | +0.7110 | -23.2890 |
| 5 s | Buy | 4,617,530 / 4,617,632 | 99.9978% | +0.6906 | -23.3094 |
| 5 s | Sell | 4,650,285 / 4,650,500 | 99.9954% | +0.7934 | -23.2066 |
| 30 s | Buy | 4,617,142 / 4,617,632 | 99.9894% | +0.9104 | -23.0896 |
| 30 s | Sell | 4,649,926 / 4,650,500 | 99.9877% | +0.6436 | -23.3564 |

The assumed round-trip cost is 24 bps (10 bps taker fee + 2 bps slippage per side). This is an explicit scenario, not a validated fee schedule or complete execution model.

## Interpretation and decision

1. The integrity gates passed, so the descriptive event study is usable as a research observation for this exact archive window.
2. Every pooled gross mean is below 1 bp. The assumed 24 bps round-trip cost is far larger than the measured average gross markout at every horizon and side.
3. The positive-net percentages after this fixed cost assumption are very small (0.2576%–3.1415% depending on side and horizon); these are outcome frequencies under the stated proxy, not executable trade opportunities.
4. The metric compares an observed trade print with a later visible liquidation-side top-of-book quote. It does not model whether an entry or exit could actually be filled, queue priority, displayed size, market impact, latency, hidden/RPI liquidity or position constraints.
5. The three-day sample is not a strategy backtest and cannot establish future performance.

**Research gate:** do not promote a strategy, tune parameters against this sample, or infer profitability. Preserve the result as a negative/insufficient edge finding under the stated cost scenario. Any further work should first define an independent, pre-registered hypothesis and a defensible execution-cost/availability model, then validate it on a separate time window. Remain historical/PAPER only.

## Scope and safety

Documentation only. No strategy, trading logic, live orders, accounts, API credentials, dependencies, paid data, or local runtime changes. This PR remains Draft and unmerged, stacked on cycle 201 (#666), not `main`.
