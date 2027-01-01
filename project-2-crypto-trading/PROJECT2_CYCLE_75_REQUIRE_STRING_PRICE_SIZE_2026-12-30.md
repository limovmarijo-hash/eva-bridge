# Project 2 — cycle 75: require exact string price/size fields

## Finding

The Bybit snapshot/delta side parser converted every JSON value through `str(...)` before constructing Decimal. That accepted JSON numeric price/size values (including floats) even though the exchange order-book payload represents these decimal fields as strings. A JSON float may already have lost lexical precision before Decimal receives it.

## Isolated correction

- Require both members of every price/size pair to be JSON strings before Decimal parsing.
- Reject numeric prices and sizes as malformed side data before replay clocks, sequence state, snapshot counters, or book state can change.
- Add bid/ask and initial/replacement snapshot regressions; subsequent valid snapshot/delta/snapshot messages must still reconcile exactly.

## Scope and safeguards

Historical/PAPER-only parser hardening. No strategy changes, live trading, credentials, paid data, secrets, new dependencies, or local Lenovo changes. Draft/unmerged, stacked on Project 2 cycle 74, not main. Exact-head Python 3.10–3.14, Windows, and historical real-data replay CI are required before claiming success.
