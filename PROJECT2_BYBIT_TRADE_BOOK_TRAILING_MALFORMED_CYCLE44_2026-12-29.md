# Project 2 — cycle 44: malformed trailing book event at EOF

Date: 2026-12-29
Base: cycle 43 exact-head test branch.

## Isolated boundary

Cycle 43 verifies malformed order-book input before normal replay. This follow-up checks the complementary boundary: a malformed line after the last trade and after the final full snapshot.

## Regression

- Replay a valid two-snapshot synthetic book with one trade.
- Append a malformed JSON line after the end-of-day snapshot.
- Require the EOF drain to count the malformed line.
- Require final-snapshot reconciliation to remain independently visible and successful.
- Require book checks and the overall audit to return `REVIEW_REQUIRED`.

This guards against silently ignoring malformed trailing archive data merely because all trades have already been processed. No production code or historical archive download is changed.

## Verification

Run the matching module on Python 3.10–3.14 and Windows CI. No API credentials, accounts, live orders, paid services, new dependencies, secrets, or local Lenovo changes. Draft only; no merge to `main`.
