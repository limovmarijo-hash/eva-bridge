# Project 2 — Cycle 213: skipped update-ID integrity evidence

Date: 2027-01-01

## Finding
Independent review of cycle 212 found that the replay report exposes both `update_id_gap_events` and `update_ids_skipped`, but the fail-closed acceptance predicate checked only the event count. A malformed or incomplete report could therefore claim zero gap events while carrying a nonzero skipped-update total.

## Change
Require `update_ids_skipped` to be present as an actual integer equal to zero alongside the existing integrity counters. This is a narrow acceptance-gate correction; replay behavior and trading logic are unchanged.

## Regression coverage
- Valid complete report with zero skipped updates passes.
- Nonzero skipped-update total fails.
- Missing evidence fails.
- Boolean, float, string and null values fail closed.

## Safety
Historical/PAPER-only. No live trading, exchange credentials, paid data, new dependencies, holdout data inspection, or local runtime changes. Exact-head CI is required on Python 3.10–3.14 and Windows.

Draft/unmerged; stacked on Project 2 cycle 212 (#694), not main. No merge to main.
