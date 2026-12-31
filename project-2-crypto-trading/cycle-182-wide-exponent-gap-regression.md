# Project 2 — cycle 182: verify exact replay across a wide Decimal exponent gap

## Finding

Cycle 181 verifies that narrow caller Emax/Emin bounds no longer constrain exact arithmetic, but its regression uses a modest exponent gap. The precision calculation must also preserve a tiny fill when it is added to a very large position, then carry that exact contribution through contract-to-base conversion and funding cashflow.

## Regression

Under caller precision 6, Emax=10, and Emin=-10:
- Start with a 1E+50 contract position and apply a 1E-50 fill.
- Use a 1E-50 contract multiplier, 1E+50 mark, and 1E-50 funding rate.
- Verify the tiny contribution survives exactly in the final cashflow.
- Verify caller precision and exponent bounds remain unchanged.

This is a test-only follow-up; v3 production arithmetic is unchanged.

## Verification

Run the complete v3 synthetic test module and compilation on Python 3.10–3.14 and Windows at the exact PR head.

## Scope and limits

PAPER/historical only. Deterministic position/funding arithmetic, not an order-fill or profitability simulator. No v1/v2 modules, strategies, fees, slippage, live trading, credentials, funds, paid data, dependencies or local runtime changes. Draft/unmerged; stacked directly on Project 2 cycle 181 (#621), not `main`. No merge to `main`.
