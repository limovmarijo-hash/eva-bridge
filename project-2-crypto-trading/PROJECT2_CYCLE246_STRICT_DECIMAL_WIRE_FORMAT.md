# Project 2 — cycle 246: enforce plain decimal wire notation

## Finding

The cycle-245 parser converts raw strings with `Decimal(value)`, but Python's Decimal constructor also accepts surrounding whitespace, exponent notation, underscores and other forms that are not plain exchange decimal text. Accepting these forms weakens the stated wire-format contract even though the resulting numeric value is finite and positive.

## Correction

- Require an ASCII plain-decimal lexical form: digits with an optional fractional part containing at least one digit.
- Continue to reject binary floats, signs, exponent notation, whitespace, underscores, non-ASCII digits, non-finite and non-positive values.
- Add focused regression cases for each rejected lexical form.
- Preserve all snapshot identity checks, feature calculations, callers and the cycle-244 no-go decision.

## Verification

A dedicated exact-head workflow compiles Project 2 and runs the complete Bybit regression suite on Windows and Python 3.10–3.14. Synthetic parser tests are contract evidence only, not exchange-data validation or strategy evidence.

## Safety

Historical/PAPER research only. No account endpoints, credentials, live orders, funded activity, paid data, new dependencies, strategy tuning, holdout access, local runtime changes, or Project 4 behavior changes. Draft/unmerged; stacked directly on Project 2 cycle 245 (#783). No merge to main.
