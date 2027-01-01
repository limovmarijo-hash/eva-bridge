# Project 2 — cycle 200: arbitrary-precision fill sequence ordering

Date: 2026-12-31 (Europe/Zagreb)

## Purpose
Protect deterministic numeric ordering for large exchange fill sequence identifiers without narrowing them to machine-width integers or floating-point values.

## Regression
Use two same-timestamp sequence identifiers above the 64-bit range, with the input list deliberately reversed. The lower sequence adds one lot; the immediately higher sequence performs a reduce-only close. Correct numeric ordering accepts both fills. An accidental float conversion or loss of ordering would process the close first and reject it.

## Scope
Test-only PAPER/historical regression. No production arithmetic, strategy, fees, slippage, order simulation, live trading, credentials, funds, paid data, dependencies or local runtime changes. Draft/unmerged; stacked on Project 2 cycle 199, not main.
