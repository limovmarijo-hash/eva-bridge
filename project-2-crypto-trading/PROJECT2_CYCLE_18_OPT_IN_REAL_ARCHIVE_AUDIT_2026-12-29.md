# Project 2 — cycle 18: make the real-archive audit explicit and non-repeating

Date: 2026-12-29

## Starting evidence

Cycle 17 completed the full thirty-day BTCUSDT/SOLUSDT/ETHUSDT reconciliation again: 90/90 reports, 87/87 adjacent-day trade-ID boundaries, 90 VOLUME_RECONCILED rows, and no REVIEW_REQUIRED rows. The final summary job and evidence artifact both completed successfully.

The cycle-17 pull request reran the entire thirty-day public archive matrix even though its only functional change was restoring the repository checkout in the final aggregation job. This repeated a completed data audit without changing the audit inputs or reconciliation logic.

## Isolated workflow correction

- Restrict the expensive real-archive matrix to explicit historical push branches that were created for archive-audit runs.
- Keep ordinary pull-request CI focused on synthetic tests, Python 3.10–3.14, and the Windows path guard.
- Add the extracted trade-ID validator and its test file to both push and pull-request path filters so future changes to those files cannot silently skip CI.
- Do not change raw/Kline reconciliation, archive URLs, checksums, report arithmetic, or the PAPER-only research boundary.

A future longer-window audit must be introduced as a deliberately named audit branch, rather than being repeated by every routine Project 2 pull request.

## Verification gate

Require exact-head Project 2 CI on Python 3.10–3.14 and Windows path-guard. Confirm that the routine pull request does not launch the thirty-day real-archive matrix, while both the extracted validator and its tests are covered by workflow path filters.

## Safety boundary

Draft only; no merge to main. PAPER/research only; no exchange accounts, orders, funds, or live trading. No paid services, new dependencies, secrets, or local Lenovo changes.
