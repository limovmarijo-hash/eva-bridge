# Project 2 — cycle 52: reject missing trailing Bybit trade CSV fields

## Finding
Cycle 51 rejects surplus CSV cells. The adjacent malformed-row case is a short CSV record: Python's `csv.DictReader` assigns `None` to missing trailing fields. If a missing field is later passed to `Decimal`, it can raise `TypeError`, which is not part of the current row-validation exception set. Missing required trailing values must fail closed instead of aborting the audit.

## Isolated change
- Reject a row when `DictReader` reports surplus cells or any mapped value is `None`.
- Count the row once as invalid and continue the audit.
- Add a regression with missing trailing `price` and `trdMatchID` values.
- Require zero trades matched from the malformed row and overall `REVIEW_REQUIRED`.

## Scope and protection
Historical/PAPER data-quality only. No strategy, market reconstruction, or matching semantics changed. No live trading, credentials, paid data, secrets, new dependencies, or local Lenovo changes. Draft only; no merge to `main`.

## Verification
Require the focused matcher suite on Python 3.10–3.14 and Windows, plus the existing historical audit integrity checks.