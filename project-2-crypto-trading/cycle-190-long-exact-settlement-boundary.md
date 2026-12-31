# Project 2 cycle 190 — long exact settlement timestamp boundary

## Purpose
Extend cycle 189's exact-timestamp ambiguity regression to the long-position side. A reduce-only sell fill exactly at a funding settlement timestamp must be rejected, just as the short-side buy-to-close is rejected.

## Scope
Test-only. No production arithmetic, strategy, order simulation, fees, slippage, live trading, credentials, funds, paid data, dependencies, v1/v2 modules or local runtime changes. PAPER/historical only.

## Verification
Exact-head CI compiles and runs the complete v3 test suite on Python 3.10–3.14 and Windows.

Draft/unmerged; stacked on Project 2 cycle 189 (#636), not main. No merge to main.
