# Project 2 — cycle 89: preserve exact-head evidence for the snapshot update-ID gap

## Scope

Documentation-only continuation of cycle 88. This note preserves the exact hosted run and its observed result; it does not change matcher behavior, strategy, source data, or any pass/fail rule.

## Exact-head verification

- Cycle 88 head: `9d078d8201329b90ee7d5358bf9bed45cf82b38b`
- GitHub Actions run: [52735412756](https://github.com/limovmarijo-hash/eva-bridge/actions/runs/52735412756)
- Multi-day price-match artifact: `bybit-btc-multiday-price-match-cycle88`
- Artifact ID: `18236149520`
- Uploaded ZIP SHA-256: `f8dd40bc443fb443c7dc2a674b62c06d0e609752dee3b6e401e0471157e5c650`
- Artifact retention: seven days; expires 2027-01-06.
- Python 3.10–3.14 unit-test jobs and Windows price-match test job completed successfully.
- The seven-day price-match audit completed its analysis and intentionally exited nonzero because the report remains `REVIEW_REQUIRED`. This is not a clean audit and is not reported as one.

## Confirmed 2026-12-17 discontinuity

The seven-day window is 2026-12-14 through 2026-12-20 UTC. The 2026-12-17 intermediate snapshot is:

- Snapshot: `cts=1797497789280`, `ts=1797497789284`, `sequence=873621634102`, `update_id=1763700`.
- Immediately preceding applied event: delta at `cts=1797497785381`, `ts=1797497785383`, `sequence=873621608987`, `update_id=1763661`.
- Non-reset snapshot update-ID discontinuity: one event, 38 skipped IDs.
- The snapshot comparison remains a mismatch; `book_checks_passed=false`.
- The later final snapshot matches, but `all_snapshot_comparisons_match=false` remains and the day's result is `REVIEW_REQUIRED`.

## Interpretation boundary

The new counter exposes the observed discontinuity. It does not prove that the archive omitted exactly 38 delta messages, explain why Bybit emitted this snapshot, or establish that the replayed book should be treated as equivalent. The mismatch remains unresolved and must not be waived because a later snapshot matches.

This is descriptive historical/PAPER research only. No strategy changes, live trading, accounts, credentials, orders, funds, secrets, paid services, new dependencies, or local Lenovo/EVA runtime changes.

Draft/unmerged; stacked on Project 2 cycle 88, not `main`.
