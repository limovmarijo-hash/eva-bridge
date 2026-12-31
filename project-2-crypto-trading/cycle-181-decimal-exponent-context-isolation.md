# Project 2 — cycle 181: isolate exact arithmetic from caller exponent bounds

## Finding

The v3 helpers use local Decimal contexts and choose sufficient precision, but `localcontext()` inherits the caller's `Emax` and `Emin`. A caller with deliberately narrow exponent bounds can therefore make otherwise finite, exact position arithmetic overflow or underflow. This leaves exact replay dependent on more than caller precision.

## Change

Set the helper-local exponent range to the Decimal implementation's supported maximum range while retaining the computed precision. Do not mutate the caller's context; keep the change limited to the exact addition and multiplication helpers.

## Regression

Replay a large finite position under caller precision 7 with `Emax=10` and `Emin=-10`. Verify exact contract quantity and funding cashflow, then verify all caller context settings remain unchanged.

## Verification

Exact-head CI compiles v3 and runs its synthetic test suite on Python 3.10–3.14 and Windows.

## Scope and limits

PAPER/historical only. This remains deterministic position/funding arithmetic, not an order-fill or profitability simulator. No v1/v2 modules, strategies, fees, slippage, live trading, credentials, funds, paid data, dependencies, or local runtime are changed.

Draft/unmerged; stacked directly on Project 2 cycle 180 (#619), not `main`. No merge to `main`.
