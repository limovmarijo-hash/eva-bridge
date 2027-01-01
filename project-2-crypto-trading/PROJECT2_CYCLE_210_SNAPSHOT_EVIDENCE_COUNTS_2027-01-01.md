# Project 2 — cycle 210: require complete snapshot evidence counts

## Finding

The cycle-209 fail-closed predicate checked that snapshot evidence lists were non-empty and that every returned entry matched. It did not require the evidence counts to correspond to the reported snapshot count. An internally truncated report could therefore pass with missing snapshot-depth entries or missing intermediate comparisons.

## Change

Require actual integer message and snapshot counts, at least two snapshots, exactly one depth record per snapshot, and exactly one comparison per snapshot after the first. Keep the existing CRC, depth, defect-counter and comparison-match gates unchanged.

## Synthetic regression

Cover complete evidence, missing and excess depth records, missing and excess comparisons, and non-integer or boolean count values. No exchange archive or pre-registered holdout data is downloaded or inspected.

## Scope

Historical/PAPER-only data-integrity hardening. No strategy, live orders, credentials, paid data, new dependencies or local runtime changes. The cycle-205 pre-registration and holdout remain unchanged.

## Verification

Require exact-head compilation and the full order-book replay and queue-imbalance suites on Python 3.10–3.14 and Windows. Keep Draft/unmerged; do not merge to main.
