# Project 2 — cycle 198: numeric fill sequence ordering with reduce-only boundary

Date: 2026-12-31 (Europe/Zagreb)

## Purpose
Strengthen deterministic historical/PAPER replay coverage for numeric sequence ordering when ordering changes whether a reduce-only fill is valid.

## Regression
Provide same-timestamp fills in reverse input order: sequence 10 is a reduce-only close, while sequence 2 first adds the quantity needed for that close. The replay must apply integer sequence order (2 before 10), accept the close, and report the exact zero position and two applied fills. A lexical sequence sort or input-order replay would fail this scenario.

## Scope
Test-only regression. No production arithmetic, strategy, fees, slippage, order simulation, live trading, credentials, funds, paid data, dependencies or local runtime changes. In-memory values only. Draft/unmerged, stacked on Project 2 cycle 197, not main.
