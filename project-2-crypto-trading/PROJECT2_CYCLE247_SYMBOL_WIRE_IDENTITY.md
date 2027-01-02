# Project 2 — cycle 247: validate Bybit symbol wire identity

## Finding

Cycle 246 tightened raw decimal wire notation, but `expected_symbol` still accepted any non-empty uppercase string. Values containing whitespace, punctuation, or non-ASCII lookalike characters could pass the local argument check if the event repeated the same malformed identity.

## Correction

- Require the expected Bybit symbol to match uppercase ASCII letters and digits only.
- Preserve numeric-leading symbols such as `1000PEPEUSDT`.
- Add regression cases for empty, whitespace-padded, embedded-whitespace, punctuation, lowercase, and full-width Unicode values.
- Keep topic/data symbol binding, snapshot validation, Decimal feature calculations, and the cycle-244 no-go decision unchanged.

## Verification

A dedicated exact-head workflow compiles Project 2 and runs the complete Bybit regression suite on Windows and Python 3.10–3.14. Synthetic identity tests are contract evidence only, not exchange-data validation or strategy evidence.

## Safety

Historical/PAPER research only. No account endpoints, credentials, live orders, funded activity, paid data, new dependencies, strategy tuning, holdout access, local runtime changes, or Project 4 behavior changes. Draft/unmerged; stacked directly on Project 2 cycle 246 (#784). No merge to main.
