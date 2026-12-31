# Project 2 — cycle 194: interleaved multi-instrument settlement isolation

Date: 2026-12-31 (Europe/Zagreb)

Base: Project 2 cycle 193 (#644), head `c930bd4aef264cd2ed99bf68b9c6b2722a0604c6`.

## Objective
Add a focused PAPER/historical regression for multiple instruments whose settlement rows are interleaved in reverse input order across two timestamps.

## Test
Two venue/symbol identities have independent initial positions, contract multipliers and reduce-only fills at different timestamps. The test verifies global deterministic ordering by settlement timestamp, venue and symbol; each settlement replays only its own instrument's prior fills; and contract/base quantities, funding cashflows and applied-fill counts remain isolated.

## Boundaries
Test-only. No production arithmetic, strategy, fees, slippage, order simulation, live trading, credentials, funds, paid data, dependencies or local runtime changes. Draft/unmerged; stacked on cycle 193, not main. No merge to main.

## Verification
Exact-head CI compiles and runs the full v3 unit suite on Python 3.10–3.14 and Windows Python 3.12.
