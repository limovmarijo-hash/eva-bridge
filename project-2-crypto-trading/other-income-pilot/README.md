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
- Amounts with non-zero fractional cents (for example `1.005`) are flagged for review, preserved as source text, and excluded from totals; they are never silently rounded.
- Duplicates are flagged, never automatically deleted.
- Invalid or blank values are not guessed or repaired; the original source file remains unchanged and is identified by SHA-256.
- Input/output path collisions are rejected, including symlink or hard-link aliases, so an output cannot overwrite the source file.
- Monthly/category totals include only rows with both a valid date and a valid amount.
- Untrusted text values and column headers beginning with ASCII or full-width `=`, `+`, `-`, or `@` after leading whitespace, or beginning with tab/CR/LF, are prefixed with an apostrophe in spreadsheet-facing CSV output. Header collisions created by neutralization are rejected. Valid parsed numeric amounts and dates are not altered.
- This is a mitigation, not a guarantee for every spreadsheet importer. Verify behavior in the target Excel/LibreOffice version before any real client delivery.
- The script uses only the Python standard library.

This is not bookkeeping, tax advice, audit, or a production-ready client-data processor. It is not ready for real customer data. Before any real client work, establish the applicable Croatian legal/tax route, data-processing roles, security controls, retention/deletion policy, and a lawful basis for processing. Do not accept sensitive or unnecessary personal data.
