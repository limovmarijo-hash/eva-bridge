# Project 2 — cycle 85: distinguish reset snapshot boundaries from replay mismatches

## Finding
The seven-day historical audit in cycle 84 correctly returned `REVIEW_REQUIRED` because snapshot comparisons did not match the replay. The day-level detail shows two update-ID reset boundaries on 2026-12-15 and a separate non-reset checkpoint mismatch on 2026-12-17. Comparing a reset snapshot with the prior epoch's book is not a valid continuity check, but the non-reset mismatch must remain a hard review failure.

## Isolated correction
- Detect a genuine update-ID reset boundary (`u == 1` and lower than the prior update ID).
- Record the skipped cross-epoch comparison explicitly, then use the reset snapshot as the new replay baseline.
- Continue strict comparisons for every non-reset snapshot; a later matching final snapshot must not erase an earlier non-reset mismatch.
- Add deterministic regressions for both cases.
- Extend the existing Python 3.10–3.14 and Windows test jobs to execute the matcher regression. Rerun the seven-day trade-versus-book price-match audit as a direct validation of the reset-boundary correction. Skip the separate seven-day archive/clock audit in this cycle because it was already exercised by cycle 84.

## Verification boundary
This is historical/PAPER-only book-replay integrity work. The correction must not convert non-reset snapshot mismatches into passes. The cycle-84 data still requires review for its non-reset mismatch on 2026-12-17 and any other remaining failed daily gates.

No strategy changes, live trading, credentials, accounts, orders, funds, secrets, paid services, new dependencies, or local Lenovo/EVA runtime changes.
