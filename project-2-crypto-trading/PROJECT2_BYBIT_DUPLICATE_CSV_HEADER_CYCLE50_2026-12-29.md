# Project 2 — duplicate trade CSV header rejection (cycle 50)

## Finding
Python's `csv.DictReader` silently maps repeated header names to one dictionary key (the later column wins). The trade audit previously checked only whether required names were present, so a CSV with two `price` columns could pass schema validation while discarding one source column.

## Isolated correction
- Count the parsed CSV header names and report every repeated name in `duplicate_columns`.
- Treat either missing required columns or duplicate column names as a schema failure.
- Return `REVIEW_REQUIRED` before consuming trade rows; no ambiguous trade values enter the comparison.
- Preserve the existing `missing_columns` report and all downstream audit behavior for valid headers.

## Regression
A duplicate required `price` header with distinct values is rejected, the schema is marked invalid, no rows are counted, and the overall audit remains fail-closed as `REVIEW_REQUIRED`.

## Scope
One focused parser hardening change and its regression. Historical/PAPER data-quality only. No live trading, credentials, paid data, new dependencies, secrets, or local Lenovo changes. Draft only; no merge to `main`.

## Verification gate
Exact-head Python 3.10–3.14 and Windows tests. Results are reported only after the workflow completes.
