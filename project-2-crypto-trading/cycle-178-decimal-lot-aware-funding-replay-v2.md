# Project 2 — cycle 178: Decimal lot-aware funding replay v2

## Finding

The legacy funding replay v1 stores quantities and prices as binary floats and uses a fixed 1e-12 tolerance for reduce-only validation and flat-position snapping. That tolerance is not tied to an exchange instrument's lot size; a valid tiny position can be erased, and a one-lot over-close can be accepted for sufficiently small quantities.

## Change

Add an isolated v2 replay module. It uses Decimal inputs, an explicit venue/symbol instrument specification, contract quantity step and base-asset contract multiplier. Initial positions and fills must align exactly to the instrument step. Reduce-only validation rejects any exact over-close, and flat positions are recognized only at exact zero. Float inputs are rejected rather than silently converted. The existing v1 module and its callers remain unchanged.

## Verification

Exact-head CI compiles v2 and runs synthetic tests on Python 3.10–3.14 and Windows. Tests cover exact long/short cashflows, exact lot close, one-lot over-close, quantities below the former 1e-12 threshold, quantity-step alignment, contract multiplier conversion, float rejection, event ordering, duplicate sequences and per-settlement replay.

## Scope and limits

PAPER/historical only. This is a deterministic position/funding replay, not an order-fill or profitability simulator. No strategy promotion, live orders, exchange credentials, funds, paid data, new dependencies or local runtime changes. No change to v1.

Draft/unmerged; stacked directly on Project 2 cycle 177 (#611), not main. No merge to main.
