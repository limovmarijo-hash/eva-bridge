# Project 2 — strict Bybit book integer fields (cycle 45)

Date: 2026-12-29  
Base: PR #309 / cycle 44.

## Gap found

The streaming trade/book matcher used Python's `int()` directly for Bybit `ts`, `cts`, `u`, and `seq`. That conversion silently accepts booleans and numeric strings and truncates floating-point values. These are schema violations, but could be accepted as valid event clocks or sequence identifiers.

## Isolated correction

- Require each of the four fields to be a JSON integer (reject booleans, floats, and strings).
- Count invalid values through the existing malformed/missing-field gate.
- Keep the existing fail-closed `REVIEW_REQUIRED` outcome.
- Add trailing-event regressions for boolean `ts`, floating `cts`, string `u`, and boolean `seq`.
- Preserve independent final-snapshot reconciliation in each case.

Historical/PAPER data-quality work only. No live trading, credentials, paid data, new dependencies, secrets, or local Lenovo changes. Draft only; no merge to `main`.
