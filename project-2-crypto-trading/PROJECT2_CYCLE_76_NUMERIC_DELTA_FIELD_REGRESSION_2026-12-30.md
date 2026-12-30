# Project 2 — cycle 76: reject numeric JSON delta price/size values

## Finding

Cycle 75 added regressions for numeric price/size values in malformed snapshots. The same shared parser validates delta sides, but there was no direct regression proving that malformed numeric delta values are rejected before replay clocks, sequence state, or book mutation.

## Isolated verification

- Add bid/ask regressions for numeric price and numeric size values in a delta after a valid initial snapshot.
- Place the malformed event before a valid delta and replacement snapshot.
- Assert the invalid event does not advance clocks, sequence counters, snapshot/delta counts, or alter the reconstructed book.
- Require the later valid snapshot comparison to reconcile exactly.

## Scope and safeguards

Historical/PAPER-only test coverage. No strategy changes, live trading, credentials, paid data, secrets, new dependencies, or local Lenovo changes. Draft/unmerged, stacked on Project 2 cycle 75, not main. Exact-head Python 3.10–3.14, Windows, and historical real-data replay CI are required before claiming success.
