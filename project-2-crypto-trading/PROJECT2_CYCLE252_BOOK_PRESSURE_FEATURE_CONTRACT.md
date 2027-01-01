# Project 2 — cycle 252: implement Decimal book-pressure feature contract

## Implementation

Adds a small feature-contract module that consumes only an identity-bound `DecimalBookSnapshot`. It calculates the two cycle-251 preregistered features using exactly five valid levels per side:
- top-of-book microprice displacement from mid, in basis points;
- five-level bid/ask depth imbalance.

Both remain Decimal values. Positive, negative and exact-zero values map deterministically to long, short and neutral directions. The module fails closed for non-snapshot input, fewer than five levels on either side, or non-finite feature values.

## Regression coverage

Synthetic tests cover positive/negative/zero direction, exact Decimal output, incomplete depth rejection and rejection of unvalidated input. The tests do not load archives, calculate market markouts or access holdout data.

## Verification gate

The exact-head workflow compiles the complete Project 2 directory and runs all Bybit regression tests on Windows and Python 3.10–3.14. Do not mark verified until all six jobs pass on the final head.

## Scope and safety

Feature-contract implementation only. No strategy tuning, market-result calculation, holdout access, live trading, credentials, paid data, new dependencies or local runtime changes. Historical/PAPER only. Draft/unmerged; stacked directly on cycle 251 (#808). No merge to main.
