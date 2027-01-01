# Project 2 — cycle 184: deterministic replay independent of input order

## Finding

Cycle 183 verifies exact cancellation followed by a tiny residual, but its fill iterable is already in timestamp/sequence order. The replay contract sorts fills by event timestamp and sequence; add a regression proving that callers may supply the same events in a different iteration order without changing the exact result.

## Regression

- Start from a large positive position.
- Supply same-timestamp fills in reverse iterable order: sequence 2 is the tiny positive residual; sequence 1 cancels the large position.
- Verify sequence ordering, exact contract quantity, contract-to-base conversion, funding cashflow, and full row equality against ordered input.

Test-only. No production arithmetic changes.

## Scope

PAPER/historical arithmetic only. No strategy, order simulation, fees, slippage, live trading, credentials, funds, paid data, dependencies, v1/v2 changes, or local runtime changes. Draft/unmerged; stacked on Project 2 cycle 183 (#624), not main.
