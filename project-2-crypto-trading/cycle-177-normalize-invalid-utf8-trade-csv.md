# Project 2 — cycle 177: normalize invalid UTF-8 trade rows

## Finding

Cycle 176 normalizes strict CSV parser failures, but the UTF-8 text decoder can raise UnicodeDecodeError while reading a gzip CSV header or row. That bypasses the scanner's established trade_archive_row_invalid contract.

## Change

Normalize Unicode decoding failures at the same narrow CSV input boundaries as csv.Error. Add a synthetic gzip regression containing an invalid UTF-8 byte in a trade row.

## Verification

Exact-head CI compiles and runs the bounded scanner unit tests on Python 3.10–3.14 and Windows. The test uses a temporary synthetic gzip file; no public archive is downloaded.

## Scope and limits

PAPER/research-only. No strategy, replay matching, fees, slippage, order simulation, live trading, credentials, paid services, new dependencies or local runtime changes. No public archive is downloaded again.

Draft/unmerged; stacked directly on Project 2 cycle 176 (#603), not main. No merge to main.
