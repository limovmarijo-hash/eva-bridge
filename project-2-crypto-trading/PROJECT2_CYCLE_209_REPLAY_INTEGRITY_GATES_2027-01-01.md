# Project 2 — cycle 209: fail-closed order-book replay integrity gates

## Finding

The existing snapshot/delta replay report counted update-ID gaps and deletion misses, but the live replay acceptance predicate did not reject either. It also did not reject reset snapshots or crossed/empty top-of-book states. That could allow a replay to be labelled successful despite violating the cycle-205 pre-registration's data-integrity rules.

## Change

Add an explicit reusable integrity predicate and make the archive replay's `BOOK_REPLAY_OK` status depend on all required counters being present and zero:
- parse and required-field errors;
- symbol mismatches;
- timestamp, CTS, update-ID and sequence regressions;
- update-ID reset snapshots and update-ID gaps;
- deletion misses;
- empty or crossed top-of-book states.

Retain the existing requirements for at least two snapshots, complete 200-level sides, and exact replay-to-next-snapshot comparisons. Missing integrity evidence fails closed.

## Synthetic verification

No archive is downloaded and no holdout is inspected. Synthetic tests verify a clean replay passes, each integrity defect independently fails, omitted counters fail closed, snapshot evidence is mandatory, and a crossed book is counted even when a later snapshot matches.

## Scope and safety

Historical/PAPER-only data-integrity hardening. No strategy, order placement, credentials, paid data, new dependencies, or local runtime changes. The cycle-205 pre-registration and its untouched evaluation window remain unchanged.

## Verification

Require exact-head compilation and the full order-book replay and queue-imbalance unit suites on Python 3.10–3.14 and Windows. Keep this PR Draft and unmerged; do not merge to main.
