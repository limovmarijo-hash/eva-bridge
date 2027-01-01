# Project 2 — cycle 195: same-time cross-instrument fill sequence isolation

Date: 2026-12-31 (Europe/Zagreb)

Base: Project 2 cycle 194, branch `research/project2-cycle193-interleaved-settlement-isolation-cycle194-2026-12-31`.

## Objective
Verify that identical fill sequence numbers at the same event timestamp remain independent across distinct venue/symbol identities.

## Regression
Two instruments each receive sequence 1 at timestamp 1500, with opposite-signed position changes and distinct contract multipliers. The replay must accept both events, apply each only to its own instrument, and return deterministic venue/symbol ordering with exact contract quantities, base quantities, funding cashflows and applied-fill counts.

This complements cycle 194's interleaved-settlement coverage and existing duplicate-sequence rejection for a repeated identity; it does not change production arithmetic.

## Boundaries
Test-only, PAPER/historical. No strategy, fees, slippage, order simulation, live trading, credentials, funds, paid data, dependencies or local runtime changes. Draft/unmerged; stacked on cycle 194, not main. No merge to main.

## Verification
Exact-head CI compiles and runs the full v3 test suite on Python 3.10–3.14 and Windows Python 3.12.
