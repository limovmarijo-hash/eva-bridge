# Project 2 — cycle 244: close the first Bybit executable-side markout gate (no promotion)

## Question and scope

Cycle 242 introduced a predeclared same-venue Bybit Linear top-of-book markout diagnostic. Cycle 243 added fail-closed validation of requested-symbol `trdMatchID` values and re-ran the eight existing BTCUSDT/SOLUSDT training slices for 2026-12-26 through 2026-12-29.

This cycle records the independent review of all eight cycle-243 JSON artifacts and closes this diagnostic gate. It does not tune a strategy, change trading behavior, or access the 2026-12-30 candidate holdout.

## Exact-head verification

Project 2 cycle 243 head:
`3ad56fe6a1dc87a73093d01d13d3e0494724ba9a`

GitHub Actions run `53117969776` completed successfully with 14/14 jobs:
- Windows and Python 3.10–3.14 regression/compile jobs: 6/6 successful.
- Eight independent public archive markout jobs: 8/8 successful.
- All eight reports independently inspected from their uploaded JSON artifacts.
- Every report has `TRADE_BOOK_MARKOUT_DIAGNOSTIC_OK`, trade and order-book basic checks true, and zero strict book replay errors.
- All trade timestamps lie within their requested UTC day. The `trade_coverage_ok` field is the separate one-second endpoint-proximity diagnostic; it is not the trade acceptance gate, because executions are not a continuous heartbeat.

## Findings — no promotion

The fixed diagnostic used 100/250/500 ms entry-latency scenarios, 1/5/30 s horizons, a 100 USDT two-sided top-of-book entry depth gate, and a 24 bp round-trip fee-plus-assumed-slippage hurdle. Signal, deterministic random-direction and always-long controls use identical eligible samples.

Across the 72 report/scenario/horizon signal cells:
- 65/72 gross signal means were negative.
- Signal gross mean exceeded the deterministic random control in 19/72 cells and the always-long control in 25/72 cells; there is no consistent control-beating result.
- Every net-after-hurdle mean was negative, ranging from approximately -25.895 bp to -23.859 bp.
- The diagnostic is not realized PnL or a full execution model and cannot establish strategy profitability.

Four-day sample-weighted gross mean markouts (basis points), shown as signal / random-direction / always-long:

| Symbol | Entry latency | 1 s | 5 s | 30 s |
|---|---:|---:|---:|---:|
| BTCUSDT | 100 ms | -0.0219 / -0.0528 / -0.0203 | -0.0871 / -0.0294 / +0.0150 | -0.0175 / -0.0561 / -0.0402 |
| BTCUSDT | 250 ms | -0.0281 / -0.0452 / -0.0205 | -0.0836 / -0.0263 / +0.0127 | -0.0211 / -0.0199 / -0.0372 |
| BTCUSDT | 500 ms | -0.0313 / -0.0397 / -0.0167 | -0.0786 / -0.0190 / +0.0108 | -0.0173 / -0.0050 / -0.0434 |
| SOLUSDT | 100 ms | -1.6999 / -1.6678 / -1.6668 | -1.7056 / -1.6210 / -1.6466 | -1.7165 / -1.5895 / -1.7160 |
| SOLUSDT | 250 ms | -1.6958 / -1.6692 / -1.6732 | -1.7054 / -1.6306 / -1.6639 | -1.7158 / -1.5917 / -1.7074 |
| SOLUSDT | 500 ms | -1.6816 / -1.6602 / -1.6822 | -1.7052 / -1.6370 / -1.6786 | -1.7150 / -1.5888 / -1.7081 |

## Decision

Do not promote this signed-minute-flow markout into a strategy and do not spend the candidate holdout on a training result that has not cleared its predeclared falsification gate. Preserve the 2026-12-30 candidate holdout and 2026-12-31 data-quality-only day untouched.

No threshold, latency, horizon, or asset selection was changed after observing results. No live trading, account endpoints, credentials, funded activity, paid data, new dependencies, or local runtime changes. This is a research decision record only; all original JSON reports remain in their GitHub Actions artifacts.

Draft/unmerged; stacked directly on Project 2 cycle 243 (#776). No merge to main.
