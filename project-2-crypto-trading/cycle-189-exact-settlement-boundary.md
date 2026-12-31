# Project 2 cycle 189 — exact settlement timestamp boundary

## Discovery
Cycle 188 confirms that fills strictly before a funding settlement affect that settlement, while later fills do not. The implementation deliberately rejects a fill whose timestamp exactly equals the settlement timestamp because the ordering is ambiguous without an additional event-order contract.

## Regression
A short position with a reduce-only partial close at exactly the funding settlement timestamp must raise the explicit ambiguity error. This pins the boundary behavior and prevents a future refactor from silently including or excluding the fill.

## Scope and verification
Test-only. No production arithmetic, strategy, order simulation, fees, slippage, live trading, credentials, funds, paid data, dependencies, v1/v2 modules or local runtime changes. PAPER/historical only. Exact-head CI compiles and runs the full v3 test suite on Python 3.10–3.14 and Windows.

Draft/unmerged; stacked on Project 2 cycle 188 (#634), not main. No merge to main.
