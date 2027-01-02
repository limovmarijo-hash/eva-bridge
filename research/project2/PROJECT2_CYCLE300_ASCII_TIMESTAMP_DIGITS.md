# Project 2 — cycle 300: require ASCII decimal timestamp strings

## Trigger

Cycle 299 bounded oversized numeric timestamp strings and normalized Unicode digit-like text that Python's `int()` cannot convert. A remaining consistency gap is that `str.isdigit()` accepts some non-ASCII decimal digits (for example Arabic-Indic and full-width digits) that Python's `int()` converts successfully, even though JSON numeric tokens and the OKX timestamp-string contract use ASCII decimal notation.

## Narrow correction

- Recognize textual millisecond timestamps only when the string is ASCII and decimal.
- Leave non-ASCII digit strings unparsed rather than silently accepting a different numeric grammar.
- Add offline listing regressions for Arabic-Indic and full-width digits, alongside the existing oversized and superscript cases.
- Require rejected values to remain missing coverage and never set `coverage_complete`.

## Verification

The exact-head Project 2 parser workflow must compile the probe and pass the complete offline unit suite. Public metadata access and artifact upload remain skipped for pull-request validation.

## Preservation

Project 2 remains PAPER-only. Historical schema/RPI gate remains OPEN; research-source approval NOT GRANTED. The 2026-12-30 holdout remains locked and 2026-12-31 remains data-quality-only. No archive sample is authorized. No market calculations, network requests, credentials, paid services, new dependencies or local runtime changes. No Project 4 changes. Draft/unmerged. No merge to `main`.
