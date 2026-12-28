# Project 2 — synthetic XLSX LibreOffice round-trip verification

Date: 2026-12-28 (Europe/Zagreb)  
Scope: non-destructive compatibility check of the existing synthetic pilot workbook.  
Status: LibreOffice open/save/reopen passed in the available execution environment; Microsoft Excel and the user's Lenovo installation were not tested.

## Artifact identity
- Library artifact: `EVA_P2_synthetic_excel_csv_demo.xlsx`
- Original size: 11,618 bytes
- Original SHA-256: `4d75c92769b50758744a0833dc84670d8a4978388468d46dbe1485373f4ca5d6`
- The source Library artifact was not modified.

## Test environment
- LibreOffice: 25.2.3.2 (Build 520)
- openpyxl: 3.1.5
- Test performed in an isolated temporary directory; no customer or personal data used.

## Procedure and results
1. Opened the original workbook with openpyxl and recorded sheet names, dimensions, populated cell values/types, and formula count.
2. Opened and re-saved a copy through LibreOffice headless XLSX conversion.
3. Reopened the LibreOffice output with openpyxl and compared every populated cell value and data type against the original.
4. Reopened and re-saved the first LibreOffice output through a second independent LibreOffice profile, then reopened the second output.

| Check | Result |
|---|---:|
| Worksheets preserved | 5/5 |
| Cell value/type differences after first round-trip | 0 |
| Formula cells before/after round-trip | 0 |
| Second LibreOffice open/save pass | Success |
| Source workbook changed | No |

Worksheet dimensions after round-trip:
- `Ulaz_neuredan`: 32 × 5
- `Ocisceno`: 30 × 5
- `Dnevnik_promjena`: 40 × 4
- `Iznimke`: 2 × 4
- `Sazetak`: 12 × 3

- First LibreOffice output SHA-256: `d369e5e0f0d669c92d10dc404782cde09b77725228c06865225fe2d25ac386fa`
- Second-pass output was reopened successfully; sheet names and dimensions remained intact and formula count remained zero.

## Interpretation and limits
- This is a verified LibreOffice XLSX open/save/reopen result for this specific synthetic workbook.
- It does not prove compatibility with Microsoft Excel, other LibreOffice versions, macros, external links, or customer workbooks.
- It does not replace the separate formula-injection regression suite in PR #37. The current PR head `0fe3b878feb19bb93a350a69634f858e9085e90a` has successful workflow run `52206525687` across Python 3.10, 3.11, 3.12, 3.13 and 3.14. The latest test file SHA is `d7f8cfec25cd78d7d9d626a45de549d6bb6dfec6`; it includes formula-like payloads (`=HYPERLINK(...)`, `=1+1`) and an embedded-newline payload (`safe prefix\n=1+1`) across every text column. The earlier test-only commit `b38ad44e428ebb2b05e51c2da062b97e88c48c10` is not in the current PR commit list; later commits superseded it.
- The canonical CSV remains machine-readable output only and is not declared safe for direct spreadsheet opening.
- No production code, live trading logic, customer data, or default branch was changed.

## Next verification gates
1. <u>Completed:</u> synthetic pilot CI passed on current PR #37 head `0fe3b878feb19bb93a350a69634f858e9085e90a`, workflow run `52206525687`, across Python 3.10–3.14.
2. Perform an equivalent open/save/reopen check in Microsoft Excel when that application is available.
3. Keep CSV spreadsheet-safety status explicitly unresolved until a source-preserving neutralization policy and regression suite are verified.

**Conclusion:** LibreOffice round-trip passed for the current synthetic workbook. Excel compatibility and the latest PR #37 test commit remain unverified.
