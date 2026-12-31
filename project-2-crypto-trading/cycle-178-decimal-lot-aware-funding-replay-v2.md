# Project 2 — cycle 178: exact contract-aware funding replay v3

## Finding

The existing funding replay v2 prototype models base quantities and a quantity step but does not bind a contract multiplier to the venue/symbol. Earlier v2 draft work also identified important Decimal-context hazards: large additions/multiplications and lot checks must remain exact under a caller's reduced Decimal precision.

## Change

Leave the existing v1 and v2 modules and their APIs untouched. Add a separate v3 replay that expresses positions/fills in contracts and binds each instrument to an explicit contract quantity step and base-asset multiplier. Preserve the exact-arithmetic safeguards: local Decimal contexts for addition/multiplication, integer-ratio lot divisibility, sign/copy_abs reduce-only checks, and no global context changes. Float inputs are rejected.

## Verification

Exact-head CI compiles v3 and runs synthetic tests on Python 3.10–3.14 and Windows. Tests cover exact long/short cashflows, exact lot close, one-lot over-close, sub-1e-12 positions, large quantities under Decimal precision 7, contract multiplier conversion, float rejection, lot-step validation, event ordering, duplicate sequences, and independent settlement replay.

## Scope and limits

PAPER/historical only. This is deterministic position/funding arithmetic, not an order-fill or profitability simulator. No strategy promotion, live orders, exchange credentials, funds, paid data, new dependencies or local runtime changes. Existing v1/v2 modules remain unchanged.

Draft/unmerged; stacked directly on Project 2 cycle 177 (#611), not main. No merge to main.
