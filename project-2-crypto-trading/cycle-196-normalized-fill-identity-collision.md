# Project 2 — cycle 196: normalized fill identity collision

## Purpose
Extend cycle 195's per-instrument fill-sequence isolation with the canonical-identity boundary. Venue and symbol identities are normalized by trimming surrounding whitespace and uppercasing. Two records that differ textually but normalize to the same venue/symbol, timestamp, and sequence must be rejected as a duplicate.

## Regression
- Start with a valid explicit initial position and instrument specification for `X/BTCUSDT`.
- Submit two fills at the same timestamp and sequence, one using canonical identity and one using whitespace/lowercase variants.
- Assert that replay rejects the collision with the duplicate-fill-sequence validation error.

## Scope and safety
Test-only PAPER/historical regression. No production arithmetic, strategy, fees, slippage, order simulation, live trading, credentials, funds, paid data, dependencies, or local runtime changes. The test uses in-memory values only. Stacked on Project 2 cycle 195; draft work only, no merge to main.
