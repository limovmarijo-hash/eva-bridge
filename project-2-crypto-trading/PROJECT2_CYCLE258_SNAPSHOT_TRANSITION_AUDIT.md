# Project 2 — cycle 258: classify snapshot and sequence transitions

## Finding from cycle 257
The complete inventory found zero JSON/schema errors, symbol/topic mismatches, invalid levels, timestamp regressions, update-ID jumps greater than one, and snapshot-validation errors across all eight SHA-pinned training archives. Each archive contains an initial and terminal snapshot. The inventory also counted one non-increasing update/sequence transition per archive. The existing duplicate counter incremented twice for one identical (u, seq) pair because it was incremented independently inside both field checks.

## Scope
Correct the duplicate-pair counter so one adjacent pair is counted once. Retain the separate update-ID and cross-sequence counters, record metadata for the first non-increasing transition, and classify snapshot-to-delta and delta-to-delta transitions. Explicitly identify a snapshot with u=1 following a delta as a documented reset marker; do not infer missing messages from cross-sequence jumps.

## Evidence boundary
This cycle adds structural classification only. It does not reconstruct book state, label sequence jumps as data gaps, calculate markouts, evaluate strategy performance, or access the 2026-12-30 candidate holdout. The 2026-12-31 archive remains data-quality-only. No price/size values are added to diagnostic output.

## Verification
Synthetic tests cover a duplicated adjacent (u, seq) pair and a snapshot reset to u=1. Exact-head CI compiles Project 2 and runs the complete Bybit regression suite on Windows/Ubuntu and Python 3.10–3.14; the pinned full training inventory is repeated. Do not mark verified until all eleven jobs pass on the final head.

No live trading, credentials, paid data, new dependencies or local runtime changes. Historical/PAPER only. Draft/unmerged; stacked directly on Project 2 cycle 257 (#816). No merge to main.
