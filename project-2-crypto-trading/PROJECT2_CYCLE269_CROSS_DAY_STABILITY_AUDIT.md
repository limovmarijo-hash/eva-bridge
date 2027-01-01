# Project 2 — cycle 269: cross-day stability audit of preregistered book-pressure features

## Purpose

Cycle 268 completed the fixed training-only evaluation of top-of-book microprice displacement and five-level depth imbalance on eight SHA-256-pinned Bybit Linear BTCUSDT/SOLUSDT archives. This cycle adds an independent descriptive audit across the four training days. It does not change feature definitions, decision schedule, latency, horizons, eligibility gates, controls or the 24 bp hurdle.

## Audit contract

- Require exactly the eight cycle-255 archive identities, byte sizes and SHA-256 digests.
- Require the cycle-268 report status and successful ZIP CRC verification for every archive.
- Retain all 36 instrument/feature/latency/horizon cells.
- Aggregate each signal and its random-direction and always-long controls using the same per-archive sample counts.
- Report sample-weighted gross means, signal excess versus each control, net mean after the unchanged 24 bp hurdle, and the number of positive/negative training days.
- Reject missing/duplicate archives, mismatched controls, malformed Decimal values and non-finite numbers.

## Interpretation and boundaries

This is a descriptive stability/falsification audit, not a significance test, realized PnL, execution/fill simulation, profitability claim or strategy promotion. No thresholds, instruments, days, latencies or horizons are selected after observing results. BTCUSDT and SOLUSDT remain separate. The 2026-12-30 candidate holdout remains locked; 2026-12-31 remains data-quality-only and is not accessed. Historical/PAPER only.

CI reruns the exact cycle-268 training replay, audits its aggregate JSON output, and uploads only the aggregate audit. No raw market data, price levels, sizes, account data, credentials, paid data, new dependencies or local runtime changes.

Draft/unmerged; stacked directly on Project 2 cycle 268 (#841). No merge to main.
