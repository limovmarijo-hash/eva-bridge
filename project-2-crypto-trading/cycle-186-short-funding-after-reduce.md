# Project 2 cycle 186 — short funding after reduce-only close

## Discovery
Cycle 185 verifies that reduce-only fills can partially close and exactly close a short position, while rejecting same-direction increases and over-closes. Its new short-side assertions focus on resulting quantity; this cycle verifies the downstream funding row after a partial short close.

## Regression
Start with -0.010 contracts, apply a +0.004 reduce-only fill before settlement, and assert the resulting -0.006 contract/base position and positive 0.600000 USD funding cashflow at a 0.001 rate and 100000 mark price. This checks that the close reduces short exposure without accidentally changing the sign convention used by the funding replay.

## Scope and verification
Test-only. No production arithmetic, strategy, order simulation, fees, slippage, live trading, credentials, funds, paid data, dependencies, or local runtime changes. PAPER/historical only. Exact-head CI compiles and runs the full v3 test suite on Python 3.10–3.14 and Windows.

Draft/unmerged; stacked on Project 2 cycle 185 (#629), not main. No merge to main.
