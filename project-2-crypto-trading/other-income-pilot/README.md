# Excel/CSV cleanup pilot — synthetic demonstration

This is an internal, no-cost prototype for the Project 2 alternative-income track. It uses synthetic data only.

## Run

\`\`\`powershell
python clean_csv_pilot.py --input synthetic_input.csv --output-dir output --delimiter ";"
python -m unittest -v
\`\`\`

## Outputs

- \`cleaned.csv\`: original rows preserved, plus normalized date/amount columns, quality flags and a list of fields neutralized for spreadsheet viewing.
- \`issues.csv\`: row/field-level issues. Untrusted original values are represented in spreadsheet-safe form and accompanied by a SHA-256 of the original field value.
- \`summary.json\`: row counts, valid amount totals, monthly/category totals, issue counts, duplicate IDs, input SHA-256 and formula-neutralization count.

## Conservative rules

- Accepted dates: \`YYYY-MM-DD\` and \`DD.MM.YYYY\`.
- Accepted amounts: integer, decimal dot, decimal comma, or European thousands-dot/decimal-comma form.
- Duplicates are flagged, never automatically deleted.
- Invalid or blank values are not guessed or repaired; the original source file remains unchanged and is identified by SHA-256.
- Monthly/category totals include only rows with both a valid date and a valid amount.
- Untrusted text beginning with \`=\`, \`+\`, \`-\`, or \`@\` after leading whitespace, or beginning with tab/CR/LF, is prefixed with an apostrophe in spreadsheet-facing CSV output. Valid parsed numeric amounts and dates are not altered.
- This is a mitigation, not a guarantee for every spreadsheet importer. Verify behavior in the target Excel/LibreOffice version before any real client delivery.
- The script uses only the Python standard library.

This is not bookkeeping, tax advice, audit, or a production-ready client-data processor. It is not ready for real customer data. Before any real client work, establish the applicable Croatian legal/tax route, data-processing roles, security controls, retention/deletion policy, and a lawful basis for processing. Do not accept sensitive or unnecessary personal data.


## Nautical occupancy prototype — synthetic only

A separate prototype calculates booked/available days per vessel and month from two strict, anonymised CSV inputs. It does not modify the generic cleanup CLI.

```powershell
python nautical_occupancy_report.py --availability nautical_availability_synthetic.csv --bookings nautical_bookings_synthetic.csv --output-dir nautical_output
python -m unittest -v test_nautical_occupancy_report.py
```

The output directory must be empty. Input headers and order are strict; extra columns (including guest/contact/payment fields) are rejected. Vessel identifiers must be operator-generated pseudonymous codes in the form `V` plus 3–5 digits (for example `V001`); names, registration marks and arbitrary free text are rejected. The operator must keep any code-to-vessel mapping locally and must not send it with the CSV. This format check is not, by itself, a legal anonymisation guarantee. Date intervals are start-inclusive/end-exclusive. Confirmed bookings count toward occupied days; cancelled bookings and inquiries are counted separately. Overlaps are flagged and each calendar day is counted once. Bookings outside the declared season are flagged and excluded. The prototype uses synthetic data only and is not approved for real customer data.


**Local verification (2026-12-28):** pinned commit `0e2ef643442cfcddc8451a49fa74ace7a571f7e3` passed `py_compile`, all 12 tests (7 nautical + 5 generic CSV) and the synthetic CLI demonstration on Python 3.14 via EVA Local Bridge. This does not verify Excel/LibreOffice compatibility or authorise real-data processing.


## Pseudonymous vessel-code guard — 2026-12-28

The isolated privacy-guard branch now accepts only operator-generated `V` + 3–5 digit vessel codes in both input files. Free-text vessel names, registration-like strings and formula-like codes are rejected as `invalid_vessel_code`. The original local verification statement above applies to its earlier pinned commit. The privacy-guard code/test head `c7d6771531eaf29cb3790b307b950a507ca99dce` passed GitHub Actions run `52230746157`: compilation plus all 8 nautical regression tests on Python 3.10, 3.11, 3.12, 3.13 and 3.14 (5/5 jobs). This verifies synthetic tests only, not legal anonymisation or real-customer readiness.

**Boundary regression update:** head `42b878342fc2afe5ac75adcd4b1ef6d8a5f20673` adds explicit rejection tests for codes shorter/longer than the allowed range, lowercase prefixes and full-width Unicode digits. GitHub Actions run `52231100305` passed compilation and all 9 nautical regression tests on Python 3.10–3.14 (5/5 jobs). This remains synthetic-only verification.
