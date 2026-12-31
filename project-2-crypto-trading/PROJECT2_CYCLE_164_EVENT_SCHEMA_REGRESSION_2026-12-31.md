# Project 2 — cycle 164: pin event timestamp fallback and strict metadata

Cycle 163's real archive scan retained all BTCUSDT snapshot/delta events in independent inclusive windows for transport `ts` and exchange `cts`. The scanner accepts transport time from the top-level message, with a fallback to `data.ts` when the top-level field is absent, and strictly validates integer metadata.

This cycle adds synthetic regressions for the documented timestamp fallback and for rejecting boolean values in `ts`, `cts`, update ID, and sequence. Python treats booleans as integers in ordinary equality/type checks, so these assertions preserve the scanner's exact-integer contract.

Test-only maintenance. No archive selection, historical findings, strategy, matching, trading, fees, slippage, credentials, paid services, dependencies, or local runtime changes. PAPER/research-only. Draft/unmerged; stacked on Project 2 cycle 163, not `main`. Exact-head Python 3.10–3.14 and Windows CI required.
