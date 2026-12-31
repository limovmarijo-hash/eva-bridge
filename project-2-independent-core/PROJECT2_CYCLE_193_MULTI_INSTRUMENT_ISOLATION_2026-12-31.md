# Project 2 — cycle 193: same-time multi-instrument isolation

Date: 2026-12-31 (Europe/Zagreb)

Base: Project 2 cycle 192 (#642), head `5a318e118b242e2af459840d56da1be338815a35`.

## Objective
Add a focused regression proving that simultaneous settlement rows for separate venue/symbol identities remain isolated and are returned in deterministic venue/symbol order.

## Test
The test supplies instrument specifications, initial positions, fills, and settlements in deliberately mixed input order. Both instrument lot steps are explicit and the fixture validates each fill against its own instrument specification. It verifies independent signed contract/base quantities, funding cashflows, applied-fill counts, and deterministic output ordering.

## Boundaries
Test-only. No production arithmetic, strategy, fees, slippage, order simulation, live trading, credentials, funds, paid data, dependencies, or local runtime changes. PAPER/historical only. Draft/unmerged; stacked on cycle 192, not main. No merge to main.

## Verification
Exact-head CI: compile and full v3 unit suite on Python 3.10–3.14 plus Windows Python 3.12.
