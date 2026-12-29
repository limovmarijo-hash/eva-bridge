# Project 2 — reject escaped-equivalent duplicate Bybit JSON keys (cycle 48)

Date: 2026-12-29
Base: PR #315 / cycle 47.

## Gap examined

JSON object member names are compared after escape decoding. Thus the literal member name "s" and the escaped spelling "\\u0073" represent the same key. The duplicate-key hook should reject both spellings as a duplicate, including inside the nested order-book data object.

## Isolated regression

- Add one nested-data test with the first key spelled "s" and the second spelled "\\u0073".
- Require one parse error, preserve the preceding valid final-snapshot reconciliation, and keep the audit fail-closed as REVIEW_REQUIRED.
- No production code change; the existing object_pairs_hook is expected to provide this behavior.
- Verify Python 3.10–3.14 and Windows.

Historical/PAPER data-quality only. No live trading, credentials, paid data, new dependencies, secrets, or local Lenovo changes. Draft only; no merge to main.

## Verification status

Pending exact-head CI. Do not claim success until the escaped-equivalent test is shown passing in the workflow logs.
