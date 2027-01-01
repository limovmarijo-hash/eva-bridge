# Project 2 — cycle 173: reject surplus trade archive CSV fields

## Finding

Python's `csv.DictReader` stores values beyond the declared header in a `None` key. The scanner previously ignored that entry, silently accepting malformed rows even after cycle 172 made duplicate headers invalid.

## Change

Reject any trade CSV row containing surplus fields with the stable error `trade_archive_row_invalid`. Preserve the existing header checks, timestamp precision, trade calculations and read-only bounded scan behavior.

## Validation

A synthetic gzip CSV regression supplies one extra field and asserts fail-closed behavior. Exact-head CI runs the bounded scanner suite on Python 3.10–3.14 and Windows. No public archive is downloaded again for this schema-only change.

## Scope and limits

PAPER/research-only. No strategy, replay matching, fees, slippage, order simulation, live trading, credentials, paid services, new dependencies or local runtime changes. Historical outlier windows remain non-representative and do not establish predictive edge.

Draft/unmerged; stacked directly on Project 2 cycle 172 (#593), not `main`. No merge to `main`.
