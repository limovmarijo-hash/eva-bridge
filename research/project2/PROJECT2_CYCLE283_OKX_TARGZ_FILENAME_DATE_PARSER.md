# Project 2 — cycle 283: parse OKX module 5 archive dates

## Finding

The cycle-281 metadata probe recognizes filename dates only when a filename ends in `.zip`. The independently observed OKX module-5 metadata records use `.tar.gz` filenames, so the parser falls back to timestamp fields even when the filename itself contains the date. This creates an avoidable dependency on optional metadata fields and can classify a valid, date-labelled archive as unparseable if those fields are absent.

## Narrow correction

- Recognize both documented/observed archive suffixes: `.zip` and `.tar.gz`, case-insensitively.
- Keep the existing strict ISO date extraction and fallback behavior for other filename formats.
- Add deterministic regression cases for lowercase and uppercase `.tar.gz` suffixes, with no timestamp fields present.
- Preserve the existing `.zip` trade-archive behavior and explicit missing/unparseable coverage reporting.

## Verification

The filename-regex behavior was independently exercised against `.zip`, `.tar.gz`, uppercase `.TAR.GZ`, and an unsupported suffix. Exact-head GitHub Actions must still run the existing deterministic test suite before this correction is called CI-verified.

## Scope and safety

Metadata parser and unit tests only. No metadata endpoint is called by this change; no archive URLs are followed, no archive contents are downloaded or inspected, and no market data or features are calculated. The 2026-12-30 holdout remains locked; 2026-12-31 remains data-quality-only. Project 2 remains PAPER-only. No strategy changes, paid services, credentials, dependencies, local runtime changes, or merge to `main`.

Draft/unmerged; stacked directly on cycle 282 (#873).
