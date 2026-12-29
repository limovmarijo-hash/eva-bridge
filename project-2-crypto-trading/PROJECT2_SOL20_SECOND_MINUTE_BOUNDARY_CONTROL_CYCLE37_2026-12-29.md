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

## Exact-head result — 2026-12-29

- Final workflow head: `14deea8fb45ef629ad198805de4ce94fa9b9a17e`.
- Exact-head run `52602984674`: all seven jobs passed (Python 3.10–3.14, Windows synthetic regressions and real-archive audit). The duplicate PR-triggered run `52602990752` also completed its real-archive job successfully.
- All three official archive SHA-256 sidecars and ZIP CRC checks passed:
  - Raw trades: `65d52543316130d02be2bcc5540a10eca8d5cf8fc731ab7c6f8d13bf0f5503ef`
  - aggTrades: `624c73dc2c10efc3293f728e1968203baf6a83f42c479ed59d129242a0e597bd`
  - 1m Klines: `c7a93349d54dcce60ea5e0b4ed6fe480d5001bf4e8194832ad5b2731bbaeb298`
- Two aggTrade candidates were found within ±100 ms of 14:03; both were wholly after the boundary and neither crossed it. Candidate IDs: `1124092621` (2 raw constituents, 71.16 SOL) and `1124092622` (9 raw constituents, 56.13 SOL; 46 ms span).
- Cross-boundary aggregate count: 0. No candidate at 14:03 explains the previous-minute residual.
- Observed Kline-minus-aggTrades delta at 14:02: +377.12 SOL / +22,713.9376 USDT; taker-buy deltas are zero. The 14:03 minute has zero deltas across all four metrics.
- Status: `BOUNDARY_ATTRIBUTION_NOT_EXPLAINED`. This is a valid negative control, not a failed test and not an independent replication of the 14:02 crossing. The 14:02 residual is consistent with the incoming transfer already attributed in cycle 36; it must not be attributed again to the 14:03 boundary.
- Evidence artifact: `18178704798`.

This result reinforces the need to keep each boundary's explanation local and avoid double-counting a prior boundary's residual.
