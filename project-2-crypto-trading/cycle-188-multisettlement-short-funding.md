# Project 2 cycle 188 — multi-settlement short funding replay

## Discovery
Cycle 187 verifies short funding with a non-unit contract multiplier at one settlement. This cycle checks that a reduce-only partial close affects only settlements after the fill timestamp, while earlier settlement rows retain the original short exposure and funding cashflow.

## Regression
Start at -1.000 contracts with a 0.01 base multiplier. Apply a +0.400 reduce-only close at timestamp 1500. Supply settlements in reverse input order at 1000 and 2000. The replay must sort the output, apply zero fills to the first settlement and one fill to the second, and produce respectively -1.000/-0.01000 with +1.00000000 USD and -0.600/-0.00600 with +0.60000000 USD.

## Scope and verification
Test-only. No production arithmetic, strategy, order simulation, fees, slippage, live trading, credentials, funds, paid data, dependencies, v1/v2 modules or local runtime changes. PAPER/historical only. Exact-head CI compiles and runs the full v3 test suite on Python 3.10–3.14 and Windows.

Draft/unmerged; stacked on Project 2 cycle 187 (#632), not main. No merge to main.
