# Project 2 — XLSX LibreOffice round-trip acceptance

Date: 2026-12-28 (Europe/Zagreb)  
Branch: `research/project2-xlsx-libreoffice-roundtrip-2026-12-28`  
Status: isolated synthetic acceptance test; CI result is pending until the workflow completes.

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
