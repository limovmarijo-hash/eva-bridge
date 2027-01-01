# Project 2 — cycle 55: fail closed on malformed CSV headers

## Independent finding
Cycle 54 wraps row iteration in a strict-CSV error boundary, but csv.DictReader.fieldnames parses the header lazily before that boundary. An unterminated quoted header therefore raises csv.Error directly and prevents the matcher from returning its structured fail-closed report.

## Isolated correction
- Catch csv.Error around the first reader.fieldnames access.
- Represent an invalid header as an empty header with all required columns missing.
- Record csv_parse_errors and the distinct header_parse_errors counter.
- Mark the schema invalid and return REVIEW_REQUIRED without consuming trade rows.
- Preserve the existing data-row strict parsing behavior and counters.

## Regression contract
A malformed quoted header must return normally with:
- schema_ok == False;
- row_count == 0 and invalid_rows == 0 (the malformed record is the header, not a trade row);
- csv_parse_errors == 1 and header_parse_errors == 1;
- overall_status == REVIEW_REQUIRED.

The existing unterminated data-row regression remains unchanged.

## Scope and protection
Historical/PAPER-only parser hardening. No strategy, book reconstruction, trade matching semantics, live trading, credentials, paid data, secrets, new dependencies, or local Lenovo changes. Draft only; no merge to main.

## Verification gate
Require exact-head Python 3.10–3.14 and Windows CI. Confirm both malformed-header and malformed-data-row regressions execute. Re-run the historical BTCUSDT archive audit where available; do not infer fill rates or profitability.
