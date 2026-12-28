# Project 2 — XLSX LibreOffice round-trip acceptance

Date: 2026-12-28 (Europe/Zagreb)  
Branch: `research/project2-xlsx-libreoffice-roundtrip-2026-12-28`  
Status: VERIFIED for the documented synthetic LibreOffice round trip on GitHub Actions; Microsoft Excel remains unverified.

## Purpose

The existing XLSX pilot test checked formula-like text with openpyxl immediately after export. It did not establish whether a spreadsheet application preserves the text-cell type after opening, saving and reopening the workbook. This test adds one real application round trip using LibreOffice Calc in a disposable CI runner.

## Coverage

Synthetic description values include:
- ASCII formula prefixes `=`, `+`, `-`, and `@`;
- leading tab, CR, LF and leading whitespace;
- full-width Unicode formula prefixes;
- a HYPERLINK-like string;
- embedded comma/quote text that exercises CSV quoting before XLSX export.

The test checks the workbook before and after the LibreOffice XLSX → ODS → XLSX round trip:
- untrusted descriptions remain text cells, not formula cells;
- validated EUR amounts remain numeric;
- summary count and amount cells remain numeric;
- the workbook can be reopened by openpyxl.

## Limits

- This is evidence for one LibreOffice Calc build in GitHub's hosted Ubuntu runner, not Microsoft Excel.
- It does not prove that CSV is safe to open directly in spreadsheet applications.
- It does not cover every spreadsheet version, locale, macro setting or downstream conversion path.
- All inputs are synthetic. No customer data or network transfer is used.
- The test does not change the pilot's CSV output policy or claim universal formula-injection safety.

## Acceptance

The test is accepted only if the real LibreOffice conversion process exits successfully and every checked cell retains the expected value and type after reopening. If the application is unavailable or conversion fails, the result is not verified.


## Verification update — 2026-12-28 10:33 Europe/Zagreb

- Project 2 PR #61 added exact aggregate assertions on top of the LibreOffice round-trip test.
- Exact tested head: `f84dfbc665cbdfffb172b6043c3cfb4ae50704cb`.
- GitHub Actions run `52276601692`: successful.
- The `libreoffice-roundtrip` job completed successfully, including installation of test dependencies, Python compilation, and the real LibreOffice save-and-reopen acceptance test.
- The additional assertions verified exactly one summary row, month `2026-11`, 14 included rows, and EUR total 17.50.
- Evidence is limited to the tested LibreOffice build in the hosted Ubuntu runner. Microsoft Excel behavior and direct CSV spreadsheet safety remain UNVERIFIED.
- No production code, client data, invoicing, or commercial activity was involved. Project 2 crypto research remains PAPER-only.

## Expanded all-column verification — 2026-12-28 11:53 Europe/Zagreb

- Project 2 PR #64 extended the synthetic acceptance test from the description field to every untrusted text column: `datum`, `oznaka_naloga`, `kategorija`, and `opis`, plus generated `status` cells.
- Test payloads include ASCII and full-width formula prefixes, leading whitespace, actual tab/CR/LF characters, HYPERLINK-like strings, and embedded CSV quote/separator content.
- Each tested cell is asserted to remain a string cell (not a formula cell) both immediately after XLSX export and after the real LibreOffice XLSX → ODS → XLSX save/reopen round trip.
- A source review caught escaped backslash fixtures instead of actual control characters. The fixtures were corrected in exact head `69461465b8cc58cf906dfe3cb70cb4c4777488c8`.
- GitHub Actions run `52289254263` on that exact head completed successfully; its LibreOffice round-trip job, compilation step and dependencies step all passed.
- This remains synthetic test evidence for the hosted LibreOffice environment only. Microsoft Excel behavior, direct CSV spreadsheet opening, and universal formula-injection safety remain UNVERIFIED.
- No production code, crypto strategy, client data, invoices, external uploads or commercial activity were involved. Project 2 remains PAPER-only.
