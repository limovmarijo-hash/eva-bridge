# Project 2 — cycle 180: validate initial positions across instruments

## Audit finding

Cycle 179 added the missing-initial-position guard for instruments with fills and no settlements. Its focused regression used one instrument. The invariant is per instrument, so a partial initial-position map must also fail when one filled instrument has a position and another filled instrument does not.

## Regression

Provide valid specifications and fills for BTCUSDT and ETHUSDT, but an initial position only for BTCUSDT and no settlements. The replay must raise the existing `missing explicit initial position` error. This verifies the guard applies to every grouped instrument rather than only the first or a single-instrument case.

## Scope

Test-only follow-up. No v3 production logic, v1/v2 modules, strategies, fees, slippage, order simulation, live trading, credentials, paid data, dependencies, or local runtime are changed. PAPER/historical only.

## Verification

Exact-head CI compiles v3 and runs its synthetic test suite on Python 3.10–3.14 and Windows.

Draft/unmerged; stacked directly on Project 2 cycle 179 (#617), not `main`. No merge to `main`.
