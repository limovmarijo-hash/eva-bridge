# Excel/CSV cleanup pilot — synthetic demonstration

This is an internal, no-cost prototype for the Project 2 alternative-income track. It uses synthetic data only.

## Run

```powershell
python clean_csv_pilot.py --input synthetic_input.csv --output-dir output --delimiter ";"
python -m unittest -v
```

## Outputs

- `cleaned.csv`: original rows preserved, plus normalized date/amount columns and quality flags.
- `issues.csv`: row/field-level issues with original values.
- `summary.json`: row counts, valid amount totals, monthly/category totals, issue counts, duplicate IDs, and input SHA-256.

## Conservative rules

- Accepted dates: `YYYY-MM-DD` and `DD.MM.YYYY`.
- Accepted amounts: integer, decimal dot, decimal comma, or European thousands-dot/decimal-comma form.
- Duplicates are flagged, never automatically deleted.
- Invalid or blank values are preserved in original columns; normalized fields remain blank.
- Monthly/category totals include only rows with both a valid date and a valid amount.
- No data is invented or silently repaired.
- The script uses only the Python standard library.

This is not bookkeeping, tax advice, audit, or financial advice. It is not ready for real customer data. Before any real client work, establish the applicable Croatian legal/tax route, data-processing roles, security controls, retention/deletion policy, and a lawful basis for processing. Do not accept sensitive or unnecessary personal data.
