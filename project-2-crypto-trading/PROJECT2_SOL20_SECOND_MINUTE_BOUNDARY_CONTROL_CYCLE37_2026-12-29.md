# Project 2 — cycle 37: independent SOL20 minute-boundary replication

Date: 2026-12-29  
Base: PR #294 / cycle 36  
Dataset: SOLUSDT USD-M Futures, 2026-12-20

## Isolated question

Does the constituent-allocation explanation verified at 14:02 UTC also reproduce the adjacent-minute Kline-minus-aggTrades deltas at the next UTC boundary, 14:03?

This is a separate interval and a replication attempt, not an assumption that the 14:02 result is universal.

## Method

- Reuse the checksum-first, ZIP-CRC-verified SOL20 raw-trades, aggTrades and 1m Kline archives.
- Inspect all aggTrade candidates within ±100 ms of 14:03 UTC.
- Reconstruct each candidate's full raw trade-ID range and validate IDs, price, side, quantity and quote quantity.
- Split constituents by minute, aggregate every verified crossing-group transfer, and compare all four metrics on both adjacent minutes.
- Preserve the explicit not-explained result if the evidence does not reconcile.

## Verification gate

Require exact-head Python 3.10–3.14 and Windows synthetic regressions, all three official SHA-256 sidecars, ZIP CRC validation, and an inspectable JSON artifact. Do not treat an empty candidate set or unexplained residual as a pass.

## Safety and scope

Historical/PAPER-only. No strategy changes, interpolation, live trading, credentials, exchange account, paid services, new dependencies, secrets, or local Lenovo changes. Draft only; no merge to main.

## Result

Pending exact-head workflow evidence. Record candidate counts, reconstructed raw constituents, each metric comparison and archive hashes after the workflow completes.
