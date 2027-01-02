# Project 2 — cycle 273: exact-Decimal flow and full-depth OFI primitives

Implements synthetic-testable primitives from the cycle-272 preregistration only. No archives are downloaded and no historical outcomes or markouts are calculated.

- Signed aggressive quote notional uses Buy \(+pq\), Sell \(-pq\), exact Decimal-second timestamps assigned to completed UTC-minute buckets, and only RPI=0 trades. RPI=1 is counted separately and excluded.
- Full-depth OFI requires exactly 200 levels on both sides, calculates \(\Delta B_{200}-\Delta A_{200}\), aggregates in source order, and normalizes by starting combined displayed notional.
- A snapshot reset, missing/incomplete baseline, invalid state, or minute-boundary mismatch invalidates the entire minute.
- Synthetic tests cover Decimal flow, RPI exclusion, minute boundaries, invalid timestamps, full-depth totals, event OFI, incomplete depth and snapshot-reset invalidation.

Dedicated exact-head CI compiles Project 2 and runs this regression module on Windows and Ubuntu with Python 3.10–3.14. The 2026-12-30 candidate holdout remains locked; 2026-12-31 remains data-quality-only. Historical/PAPER only. No live trading, credentials, paid data, new dependencies or local runtime changes. No merge to main.

Draft/unmerged; stacked directly on Project 2 cycle 272 (#853). No feature outcomes until integration and independent review are complete.
