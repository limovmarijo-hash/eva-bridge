# Project 2 — cycle 88: report non-reset snapshot update-ID discontinuities

## Finding

The seven-day PAPER audit on 2026-12-17 reports an intermediate snapshot mismatch at cts `1797497789280`, update ID `1763700`. Its immediately preceding applied delta has update ID `1763661`, so the snapshot follows a jump of 38 update IDs. Existing continuity diagnostics count gaps on delta messages only and do not expose this non-reset snapshot transition.

## Isolated diagnostic improvement

- Count non-reset snapshot update-ID jumps separately from delta update-ID gaps.
- Record the number of skipped IDs for these snapshot transitions.
- Preserve the existing snapshot comparison, strict `REVIEW_REQUIRED` behavior, and all other pass/fail rules.
- Add a deterministic regression proving the new counters and proving a later matching snapshot does not erase an earlier mismatch.
- Re-run the seven-day PAPER audit and retain the result as a short-lived CI artifact.

## Verification boundary

This diagnostic does not establish why Bybit emitted the new snapshot, prove that the archive omitted messages, or waive any mismatch. Bybit's documentation says a new snapshot replaces the local order book; the new counters merely expose the observed update-ID discontinuity for investigation.

No strategy changes, live trading, credentials, accounts, orders, funds, secrets, paid services, new dependencies, or local Lenovo/EVA runtime changes. Draft/unmerged; stacked on Project 2 cycle 87, not `main`.
