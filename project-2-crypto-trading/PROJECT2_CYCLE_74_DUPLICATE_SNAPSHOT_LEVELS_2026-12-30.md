# Project 2 — cycle 74: duplicate snapshot-level regression coverage

## Independent review finding

Cycle 73 added per-side duplicate-price rejection in the shared snapshot/delta side parser. Its regression currently injects duplicate levels only into a delta. Initial and replacement snapshots use the same parser, but that shared behavior should be proved explicitly because an invalid initial snapshot must not initialize the book and an invalid replacement snapshot must not replace a valid replay state.

## Isolated test-only increment

- Add bid- and ask-side duplicate snapshot cases, including equivalent Decimal spellings (97.0 and 97).
- Exercise both an invalid snapshot before the first valid snapshot and an invalid replacement snapshot between valid snapshot/delta/snapshot messages.
- Verify malformed snapshots are skipped before clocks, sequence observations, initialization, snapshot counts, or replay state can be mutated; the later valid snapshots still reconcile exactly.
- No production code change: cycle 73's shared parser already rejects these cases.

## Safeguards

Historical/PAPER-only test coverage. No strategy changes, live trading, credentials, paid data, secrets, new dependencies, or local Lenovo changes. Draft/unmerged, stacked on Project 2 cycle 73, not main. Exact-head Python 3.10–3.14, Windows, and real-data replay CI required before claiming success.
