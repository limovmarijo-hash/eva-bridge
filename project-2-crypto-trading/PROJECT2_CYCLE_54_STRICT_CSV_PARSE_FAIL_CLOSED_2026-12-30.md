# Project 2 — cycle 54: fail closed on malformed trade CSV quoting

## Isolated boundary
The trade matcher now rejects blank and missing identifiers, duplicate headers, surplus fields, and missing trailing cells. Python's CSV reader defaults to permissive parsing; an unterminated quoted field can raise only when the stream is advanced, and must not escape as an exception or be mistaken for a complete audit.

## Regression contract
- Enable strict CSV parsing for the Bybit trade stream.
- Catch csv.Error at the row-iteration boundary.
- Count the malformed logical record once in row_count and invalid_rows, and expose csv_parse_errors.
- Stop consuming malformed trade input and preserve the fail-closed REVIEW_REQUIRED result.
- Add a focused unterminated-quoted-field regression.

## Scope and protection
Historical/PAPER-only parser hardening. No strategy, market reconstruction, matching semantics, live trading, credentials, paid data, secrets, new dependencies, or local Lenovo changes. Draft only; no merge to main.

## Verification
Require exact-head Python 3.10–3.14 and Windows CI, plus the public archive audit where available. Confirm the new regression executes and the malformed input cannot produce TRADE_BOOK_MATCH_AUDIT_OK.
