# Project 2 — Cycle 214: exact skipped update-ID replay count

Date: 2027-01-01

## Finding

Cycle 213 made the integrity acceptance predicate require a present, actual integer zero for `update_ids_skipped`. Review of the replay implementation found that the parser computes this counter from forward delta update-ID gaps, but the focused regression suite did not directly assert the arithmetic result.

## Regression

- Snapshot update ID 100 followed by delta update ID 105 must report one gap event and exactly four skipped update IDs.
- A consecutive delta update ID 101 must report zero gap events and zero skipped update IDs.

The tests exercise `replay_orderbook_lines` with synthetic messages only. No archive, holdout data, strategy, fees, trading behavior, credentials, paid data, dependencies or local runtime are changed.

## Verification

Require exact-head compilation and the integrity/gap-count regression sequence on Python 3.10–3.14 and Windows.

Draft/unmerged; stacked on Project 2 cycle 213 (#696), not main. No merge to main.
