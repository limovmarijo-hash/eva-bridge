# Project 2 cycle 187 — short funding with contract multiplier

## Discovery
Cycle 186 verifies the positive funding cashflow after a partial reduce-only close of a short position, but its instrument multiplier is 1. This cycle checks the same sign and exposure invariant when contracts convert to a non-unit base-asset quantity.

## Regression
Start with -1.000 contracts, apply a +0.400 reduce-only close, and settle at a 0.001 funding rate and 100000 mark price. With a 0.01 base-asset multiplier, the remaining position must be -0.600 contracts / -0.00600 base units and the short-side funding cashflow must remain positive at 0.60000000 USD.

## Scope and verification
Test-only. No production arithmetic, strategy, order simulation, fees, slippage, live trading, credentials, funds, paid data, dependencies, v1/v2 modules or local runtime changes. PAPER/historical only. Exact-head CI compiles and runs the full v3 test suite on Python 3.10–3.14 and Windows.

Draft/unmerged; stacked on Project 2 cycle 186 (#630), not main. No merge to main.
