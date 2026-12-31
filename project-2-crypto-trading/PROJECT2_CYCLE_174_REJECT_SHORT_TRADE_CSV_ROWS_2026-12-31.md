# Project 2 — cycle 174: reject short trade archive CSV rows

## Finding

Cycle 173 rejected surplus CSV fields, but `csv.DictReader` also represents missing trailing cells as `None` values. A truncated row with no symbol cell could therefore be silently skipped by the BTCUSDT symbol filter rather than rejected as malformed archive input.

## Change

Reject a trade row when it contains either surplus fields (the `None` key) or missing cells (a `None` value), before filtering by symbol. Add a synthetic gzip CSV regression with a truncated row that omits the symbol and remaining cells.

## Verification

Exact-head CI runs the bounded scanner unit tests on Python 3.10–3.14 and Windows. No public archive is downloaded again: this is a parser-boundary regression using a temporary synthetic gzip file.

## Scope and limits

PAPER/research-only. No strategy, replay matching, fees, slippage, order simulation, live trading, credentials, paid services, new dependencies or local runtime changes. Historical outlier windows remain non-representative and do not establish predictive edge.

Draft/unmerged; stacked directly on Project 2 cycle 173 (#596), not `main`. No merge to `main`.
