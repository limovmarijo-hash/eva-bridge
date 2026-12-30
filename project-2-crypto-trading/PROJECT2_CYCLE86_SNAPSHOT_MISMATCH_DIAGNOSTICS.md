# Project 2 — cycle 86: add event provenance to snapshot mismatch diagnostics

## Finding
Cycle 85's seven-day rerun correctly classifies the two 2026-12-15 update-ID reset boundaries as non-comparable epochs. The remaining review failure is isolated to the intermediate 2026-12-17 snapshot at cts 1797497789280 (update ID 1763700): the replay differs on both sides, while the final snapshot later matches. The audit currently records snapshot depths and comparison differences but omits the immediately preceding event identity, making the discontinuity harder to diagnose.

## Isolated diagnostic improvement
- Attach the compared snapshot's timestamp, cts, update ID and sequence to each snapshot comparison.
- Attach the immediately preceding applied event's type, timestamp, cts, update ID and sequence.
- Record the same provenance for intentionally skipped update-ID reset comparisons.
- Add a deterministic regression asserting that this metadata identifies the exact prior delta and compared snapshot.
- Preserve all current pass/fail rules: every non-reset snapshot mismatch remains REVIEW_REQUIRED, even if a later snapshot matches.

## Verification boundary
This cycle changes report diagnostics only. It does not relax snapshot comparisons, infer fills, change trading strategy, or alter the historical data source. Re-run the seven-day PAPER audit and use the new event provenance to investigate the 2026-12-17 mismatch. No live trading, credentials, accounts, orders, funds, secrets, paid services, new dependencies, or local Lenovo/EVA runtime changes.

Draft/unmerged; stacked on Project 2 cycle 85, not main.
