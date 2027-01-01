# Project 2 — cycle 265: iterator UTF-8 failure after blank lines

## Finding

Cycle 264 verifies a UnicodeDecodeError raised by a text iterator after one valid line. The complementary line-accounting boundary is an iterator failure after blank physical lines: blank records must still advance the physical line counter.

## Regression

A deterministic iterator yields a valid snapshot, a CRLF blank line, and an LF blank line, then raises UnicodeDecodeError from its next call. Replay must reject it as invalid_utf8_at_line:4.

## Scope

Test-only. No production replay logic, Decimal book behavior, archive selection, report scope, acquisition or data changed. Historical/PAPER only. No holdout access, trading, credentials, paid data, new dependencies or local runtime changes. The 2026-12-30 holdout remains locked and 2026-12-31 remains data-quality-only.

## Verification

Dedicated exact-head CI compiles Project 2 and runs the complete regression suite on Windows and Ubuntu with Python 3.10–3.14. All ten jobs must pass on the final head. Draft/unmerged; stacked directly on Project 2 cycle 264 (#829). No merge to main.
