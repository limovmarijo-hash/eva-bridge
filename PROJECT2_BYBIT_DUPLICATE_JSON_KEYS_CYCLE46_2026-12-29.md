# Project 2 — reject duplicate Bybit book JSON keys (cycle 46)

Date: 2026-12-29
Base: PR #312 / cycle 45.

## Gap found

Python's default `json.loads` accepts duplicate object keys and silently keeps the last value. That can make a malformed order-book event ambiguous: different consumers may interpret the same raw message differently. Cycle 45 tightened scalar types; this follow-up tightens JSON object identity without changing valid event handling.

## Isolated correction

- Parse every object with an `object_pairs_hook` that rejects duplicate keys at any nesting depth.
- Count the rejected message through the existing parse-error path.
- Keep the audit fail-closed as `REVIEW_REQUIRED`.
- Add a trailing-event regression with duplicate top-level `type` keys; preserve the valid final-snapshot reconciliation independently.
- Run Python 3.10–3.14 and Windows tests.

Historical/PAPER data-quality only. No live trading, credentials, paid data, new dependencies, secrets, or local Lenovo changes. Draft only; no merge to `main`.
