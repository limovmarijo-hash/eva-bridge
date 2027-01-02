# Project 2 — cycle 257: full training message and sequence inventory

## Purpose
Cycle 255 established exact byte sizes, SHA-256 and full ZIP CRC for all eight training archives. Cycle 256 confirmed the JSONL event envelope from bounded BTC/SOL samples. This cycle streams every record from all eight exact, SHA-pinned training archives and inventories schema, event types, timestamps and sequence transitions.

## Scope
Only BTCUSDT/SOLUSDT Linear, 2026-12-26 through 2026-12-29. Each downloaded archive must match the exact byte size and SHA-256 verified in cycle 255. The validator streams each single ZIP member without extracting or retaining data. It counts JSON/schema errors, symbol/topic mismatches, snapshot/delta counts, level-array structure, zero-size delta levels, timestamp regressions, non-increasing update/sequence IDs and jumps greater than one. Snapshots are checked with the existing DecimalBookSnapshot validator.

## Evidence boundary
This is an inventory, not order-book replay. A sequence jump greater than one is recorded but not automatically called a data gap until exchange semantics are established. No state reconstruction, markouts, strategy results or holdout access. The 2026-12-30 candidate holdout remains locked; 2026-12-31 remains data-quality-only.

No live trading, credentials, paid data, new dependencies or local runtime changes. Historical/PAPER only. No market data artifact is retained or uploaded.

## Verification
Unit tests run on Windows/Ubuntu and Python 3.10–3.14. One Ubuntu Python 3.12 job downloads and streams all eight archives. The cycle is not verified until exact-head CI and the full inventory complete successfully.

Draft/unmerged; stacked directly on Project 2 cycle 256 (#815). No merge to main.
