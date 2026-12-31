# Project 2 — cycle 197: normalized sequence reuse across timestamps

Date: 2026-12-31 (Europe/Zagreb)

## Purpose
Complement cycle 196. A fill sequence is unique per canonical instrument identity and event timestamp, not globally for the entire instrument history. Reusing the same sequence for the same normalized venue/symbol at a later timestamp must remain valid.

## Regression
Supply two fills in reverse chronological input order. Their venue/symbol strings normalize to the same instrument, and both use sequence 1 at different event timestamps. Verify replay accepts both, sorts by event time for settlement accounting, and reports cumulative applied-fill counts and exact resulting contract quantities at the two settlement cutoffs.

## Scope
Test-only PAPER/historical regression. No production arithmetic, strategy, fees, slippage, order simulation, live trading, credentials, funds, paid data, dependencies or local runtime changes. In-memory test values only. Draft/unmerged, stacked on Project 2 cycle 196, not main.
