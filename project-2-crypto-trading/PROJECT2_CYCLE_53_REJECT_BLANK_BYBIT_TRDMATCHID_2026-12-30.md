# Project 2 — cycle 53: reject blank Bybit trade match identifiers

## Finding
Cycle 52 rejects absent trailing CSV fields. A separate malformed-row case remains: a present `trdMatchID` column can contain an empty or whitespace-only value. Because the matcher did not consume this identifier, such a row could pass the trade-field checks despite the identifier being part of the required schema.

## Isolated change
- Reject a row when its required `trdMatchID` value is empty after whitespace trimming.
- Count it once as invalid and exclude it from matching.
- Add a regression covering both empty and whitespace-only identifiers.
- Preserve the existing missing-field, surplus-cell, duplicate-header, and historical audit behavior.

## Scope and protection
Historical/PAPER data-quality only. No strategy, market reconstruction, or matching semantics changed. No live trading, credentials, paid data, secrets, new dependencies, or local Lenovo changes. Draft only; no merge to `main`.

## Verification gate
Require exact-head matcher tests on Python 3.10–3.14 and Windows. Confirm the new regression executes and passes on Windows, and retain the existing Bybit audit integrity checks.