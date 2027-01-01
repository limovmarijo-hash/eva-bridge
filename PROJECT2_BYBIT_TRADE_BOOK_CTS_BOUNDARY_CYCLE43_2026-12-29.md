# Project 2 — cycle 43: exact cts boundary and malformed-event regressions

Date: 2026-12-29  
Base: Cycle 42 exact-head audit and tests, HEAD `ab4b19bd552d867cc555c291e95b692bd96f2ddd`.

## Scope

This is a test-only follow-up. It does not repeat the historical archive download or rewrite the verified cycle-42 metrics.

## New boundary coverage

1. Multiple order-book events with the same `cts` as a trade must all be applied before that trade (`cts <= trade timestamp`). A second trade at the next exact boundary verifies the following event is also applied.
2. A malformed book message must increment the parse-error count and force `REVIEW_REQUIRED`, even when the remaining stream can be parsed and trade-side checks pass.

The synthetic sequence also checks monotonic event clocks and exact final-snapshot reconciliation.

## Verification

Run the full module tests on Python 3.10–3.14 and Windows. No external archive downloads are needed for this boundary-only cycle.

Historical/PAPER-only. No API credentials, accounts, live orders, paid services, new dependencies, secrets, or local Lenovo changes. Draft only; no merge to `main`.

## Status

## Exact-head CI result — 2026-12-29

Workflow run `52611728988` completed successfully on HEAD `99231c10a6436a9a7bcf845fa144e3c4d8b51755`: all six jobs passed (Python 3.10–3.14 and Windows). The Windows log explicitly shows both new tests; each platform run completed the eight-test module successfully. No historical archive rerun was performed.
