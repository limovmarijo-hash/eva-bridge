# Project 2 — cycle 179: require initial positions for every filled instrument

## Finding

The v3 replay validates that a settlement has an explicit initial position, but it does not validate the input stream itself. A fill for a configured instrument with no initial-position record is silently ignored when the caller supplies no settlements (and only fails later if a settlement is present). This permits incomplete historical input to appear successfully replayed as an empty result.

## Change

After validating and grouping fills, require an explicit initial position for every instrument that has at least one fill, before processing settlements. Keep the existing settlement-level validation and all v1/v2 APIs unchanged.

## Regression

Supply a valid instrument specification and fill, but an empty initial-position list and no settlements. The replay must fail with the existing `missing explicit initial position` error instead of returning an empty list.

## Verification

Exact-head CI compiles v3 and runs its synthetic test suite on Python 3.10–3.14 and Windows.

## Scope and limits

PAPER/historical only. This is input-integrity validation for deterministic position/funding arithmetic, not an order-fill or profitability simulator. No strategy promotion, live orders, exchange credentials, funds, paid data, new dependencies or local runtime changes. Existing v1/v2 modules remain unchanged.

Draft/unmerged; stacked directly on Project 2 cycle 178 (#613), not `main`. No merge to `main`.
