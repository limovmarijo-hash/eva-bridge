# Project 2 — cycle 185: symmetric short reduce-only replay

## Discovery
Cycle 184 verifies that same-timestamp fills replay in explicit sequence order regardless of iterable order. The v3 replay also guards reduce-only fills against increasing or reversing a long position. The symmetric short-position path deserves an explicit regression so both signs are covered.

## Smallest change
Add a test-only case with a short initial position. Verify a partial buy-to-close leaves the exact residual short, an exact close reaches zero, a same-direction sell is rejected as an increase, and a buy larger than the short exposure is rejected as a reversal.

No production arithmetic changes. Existing v1/v2 APIs and all historical artifacts remain untouched.

## Verification and limits
Exact-head CI runs the complete v3 synthetic suite and compilation on Python 3.10–3.14 and Windows. This is accounting-contract validation only, not exchange event validation, order simulation, strategy performance, or profitability evidence.

PAPER/historical only. No strategies, fees, slippage, order simulation, live trading, credentials, funds, paid data, dependencies, or local runtime changes. Draft/unmerged; stacked on Project 2 cycle 184 (#626), not main. No merge to main.
