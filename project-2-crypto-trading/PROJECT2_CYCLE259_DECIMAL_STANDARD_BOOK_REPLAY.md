# Project 2 — cycle 259: exact-Decimal standard book replay primitive

## Purpose
Cycle 258 adds metadata-only classification of standard-channel snapshot/delta transitions. Before replaying the pinned training archives, Project 2 needs a deterministic state primitive that does not convert exchange decimal strings to binary floats.

## Implementation
Adds a separate Decimal standard-book replay module. A valid snapshot replaces prior state. Deltas update/insert nonzero levels and delete zero-size levels. The implementation validates symbol/topic identity, plain decimal wire values, level uniqueness, update ID progression, nondecreasing cross-sequence and timestamps, and a non-crossed book. Standard-channel update-ID jumps greater than one are accepted; the full-depth consecutive-update contract is not applied here. A malformed snapshot or delta invalidates local state and requires a fresh snapshot.

## Verification boundary
Synthetic tests cover snapshot replacement, delta update/insert/delete, Decimal preservation, update-ID jumps, delta-before-snapshot, stale IDs, sequence/time regressions, malformed levels, duplicate prices, crossed books, and identity mismatch. This is a software primitive only. It has not yet been run against the eight historical archives, and produces no markouts, strategy results or PnL. The next gate is a bounded replay audit against the exact SHA-pinned training archives, with reset and invalid-event counts reported separately.

No holdout access, live trading, credentials, paid data, new dependencies or local runtime changes. Historical/PAPER only. Draft/unmerged; stacked directly on Project 2 cycle 258 (#818). No merge to main.
