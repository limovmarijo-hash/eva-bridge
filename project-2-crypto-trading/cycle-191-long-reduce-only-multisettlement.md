# Project 2 cycle 191 — long reduce-only funding across settlements

Date: 2026-12-31

## Purpose
Add the long-position mirror of cycle 188's short reduce-only multi-settlement regression. A partial reduce-only sell fill after the first settlement must leave the earlier funding row unchanged and affect only later settlements.

## Assertions
- Settlement rows remain deterministically ordered even when supplied in reverse order.
- The long position remains +1.000 contracts at the earlier settlement and +0.600 after the partial close.
- Contract multiplier conversion produces +0.01000 and +0.00600 base units.
- Funding cashflow retains the long-side negative sign: -1.00000000 before the close and -0.60000000 after it.
- Applied fill counts are [0, 1].

## Scope and safety
Test-only. No production arithmetic, strategy, order simulation, fees, slippage, live trading, credentials, funds, paid data, dependencies, v1/v2 modules or local runtime changes. PAPER/historical only.

## Verification
Exact-head GitHub Actions: full v3 test suite and compilation on Python 3.10–3.14 and Windows.

Draft/unmerged; stacked on Project 2 cycle 190 (#638), not main. No merge to main.
