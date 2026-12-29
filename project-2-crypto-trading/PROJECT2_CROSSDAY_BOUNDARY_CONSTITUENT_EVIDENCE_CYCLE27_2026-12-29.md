# Project 2 — cross-day constituent evidence record (cycle 27)

Date: 2026-12-29  
Scope: historical BTCUSDT USD-M public archives; PAPER-only. This is a result-recording cycle, not a strategy or trade-type classification.

## Verified finding

Cycle 25 showed that all 29 raw IDs outside their own UTC-day aggregate ranges were inside the preceding day's aggregate ranges. Cycle 26 then reconstructed every constituent on both sides of midnight for the four matched aggregates.

The exact-head focused job in PR #221 / run [52493131013](https://github.com/limovmarijo-hash/eva-bridge/actions/runs/52493131013) completed successfully. Its real-data output establishes:

- 12 public archive ZIPs and all 12 official SHA-256 sidecars verified before parsing.
- Four exact cross-boundary aggregates reconstructed from 33/33 raw constituents.
- All 29 previously uncovered current-day raw rows are included in those four aggregates; the remaining four constituents are from the preceding UTC day.
- All four aggregates have complete contiguous raw trade IDs, exact aggregate quantity and quote-quantity sums, matching price and buyer-maker/taking-side flag, and constituent timestamps 0–99 ms after the aggregate timestamp.
- The focused job and all five Python versions (3.10–3.14) plus Windows path guard passed. Unrelated archive jobs were skipped, not counted as passes.

## Exact aggregate mapping

| Current raw archive day | Aggregate trade ID | Inclusive raw ID range | Previous-day constituents | Current-day constituents | Total | Max timestamp delta | Aggregate quantity | Quote quantity |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2026-12-15 | 3626610159 | 8519938875–8519938876 | 1 | 1 | 2 | 81 ms | 0.006 | 274.2996 |
| 2026-12-21 | 3641938655 | 8558348381–8558348387 | 1 | 6 | 7 | 88 ms | 0.216 | 10026.3528 |
| 2026-12-22 | 3643854566 | 8563388435–8563388436 | 1 | 1 | 2 | 99 ms | 0.024 | 1080.6408 |
| 2026-12-23 | 3646835961 | 8571007437–8571007458 | 1 | 21 | 22 | 82 ms | 3.313 | 159090.9226 |
| **Total** | **4 aggregates** | — | **4** | **29** | **33** | **≤99 ms** | **3.559** | **170472.2158** |

## Interpretation and limits

For these four exact BTCUSDT samples, the 29 rows previously described as uncovered by their same-day aggTrades archive are now directly verified as constituents of four aggregates timestamped in the preceding UTC day. They should be recorded as cross-boundary aggregate constituents for these samples, not assigned an unsupported special trade type.

This does not prove a universal rule for all dates, symbols, or market conditions; it does not establish strategy quality, profitability, executable fills, or live-trading readiness. The existing per-day coverage gate remains unchanged. No strategy or production trading code was modified.

## Constraints

Historical/PAPER-only. Public checksum-verified archives and ephemeral GitHub Actions only. No credentials, authenticated endpoints, live orders, funds, paid services, new dependencies, strategy changes, `main`, or stable runtime changes. Draft only; no merge.
