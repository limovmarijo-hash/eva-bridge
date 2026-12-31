# Project 2 — cycle 199: fill sequence validation boundaries

Date: 2026-12-31 (Europe/Zagreb)

## Purpose
Pin the public input contract for fill sequence identifiers independently of replay ordering.

## Regression
Verify that sequence zero is accepted as the lower inclusive boundary, while negative integers, booleans, floats, numeric strings and null are rejected with the stable `invalid fill sequence` validation error. This prevents Python's bool-as-int behavior or implicit coercion from weakening the deterministic ordering contract.

## Scope
Test-only PAPER/historical regression. No production arithmetic, strategy, fees, slippage, order simulation, live trading, credentials, funds, paid data, dependencies or local runtime changes. In-memory values only. Draft/unmerged; stacked on Project 2 cycle 198, not main.
