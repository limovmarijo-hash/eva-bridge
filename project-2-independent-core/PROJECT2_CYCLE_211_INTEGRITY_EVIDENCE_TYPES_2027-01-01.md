# Project 2 — Cycle 211: strict integrity evidence types

Date: 2027-01-01

## Finding

Cycle 210 made message/snapshot counts strict integers and reconciled the number of depth records and snapshot comparisons. A further independent review found that Python equality still permits malformed evidence: `False == 0` and `200.0 == 200`. Consequently, a boolean integrity counter or floating-point depth could satisfy the previous value comparisons.

## Change

- Require every integrity-defect counter to be an actual `int` (not `bool` or `float`) equal to zero.
- Require each snapshot's bid/ask depth fields to be actual integers equal to 200.
- Preserve the existing count, CRC, comparison, and final-snapshot gates.

## Regression coverage

Synthetic tests cover boolean, floating-point, and string-zero integrity counters, plus boolean and floating-point depth fields. A valid integer evidence report remains accepted.

## Scope and safety

Historical/PAPER-only. No exchange archive or holdout data is downloaded or inspected. No strategy, live orders, credentials, paid data, new dependencies, or local runtime changes. Exact-head CI is required on Python 3.10–3.14 and Windows.

Draft/unmerged; stacked on Project 2 cycle 210 (#691), not main. No merge to main.
