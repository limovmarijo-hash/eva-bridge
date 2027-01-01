# Project 2 — cycle 176: reject malformed trade CSV quoting

## Finding

The bounded trade-archive scanner validates row widths and symbol cells, but Python's default CSV reader is permissive about malformed quoting. An unterminated quoted field or unexpected characters after a closing quote can be silently accepted and interpreted as a different field value.

## Change

Enable strict CSV parsing and normalize parser errors to the existing `trade_archive_row_invalid` failure contract. Add synthetic gzip CSV regressions for an unterminated quoted field and invalid trailing characters after a closing quote.

## Verification

Exact-head CI runs the bounded scanner unit tests on Python 3.10–3.14 and Windows. Tests use temporary synthetic gzip files; no public archive is downloaded again.

## Scope and limits

PAPER/research-only. No strategy, replay matching, fees, slippage, order simulation, live trading, credentials, paid services, new dependencies or local runtime changes. No public archive is downloaded again.

Draft/unmerged; stacked directly on Project 2 cycle 175 (#601), not `main`. No merge to `main`.
