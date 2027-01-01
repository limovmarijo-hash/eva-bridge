# Project 2 — cycle 183: preserve a tiny residual after exact cancellation

## Finding

Cycle 182 proves that a tiny fill survives when added to a very large position. The complementary cancellation case must also remain exact: subtracting the large position and then applying a tiny fill must not round the residual to zero under a narrow caller Decimal context.

## Regression

- Begin at 1E+50 contracts.
- Apply -1E+50 and then +1E-50 fills at a deterministic timestamp/sequence order.
- Use narrow caller precision and exponent bounds.
- Verify the final contract quantity, contract-to-base conversion, funding cashflow, and unchanged caller context.

Test-only. No production arithmetic changes.

## Scope

PAPER/historical arithmetic only. No strategy, order simulation, fees, slippage, live trading, credentials, funds, paid data, dependencies, v1/v2 changes, or local runtime changes. Draft/unmerged; stacked on Project 2 cycle 182 (#623), not main.
