# Project 2 — cycle 162: compare raw order-book gap boundaries

This cycle interprets the retained exact-head cycle 156/157 event-context artifact for 2026-12-15 and 2026-12-17. The artifact ZIP was downloaded and inspected locally; its two JSON reports identify the exact target trade, five neighboring trades, and the five nearest book events on both clocks. The source archives themselves were not retained.

## Observations

| UTC day | Clock | Target trade ms | Last preceding book ms | First following book ms | Book-event boundary gap | Trade after last book | First book after trade |
|---|---:|---:|---:|---:|---:|---:|---|
| 2026-12-15 | ts | 1797321270468 | 1797321258595 | 1797321270488 | 11,893 ms | 11,873 ms | +20 ms |
| 2026-12-15 | cts | 1797321270468 | 1797321258593 | 1797321270485 | 11,892 ms | 11,875 ms | +17 ms |
| 2026-12-17 | ts | 1797497789029 | 1797497785383 | 1797497789284 | 3,901 ms | 3,646 ms | +255 ms |
| 2026-12-17 | cts | 1797497789029 | 1797497785381 | 1797497789280 | 3,899 ms | 3,648 ms | +251 ms |

For both days and both clocks, the first retained event after the target trade is a full order-book snapshot. The preceding event is a delta.

- 2026-12-15: preceding update ID 22,476,075; following snapshot update ID 1. Sequence advances from 871,600,196,119 to 871,600,268,832 (+72,713). The snapshot is an update-ID reset boundary.
- 2026-12-17: preceding update ID 1,763,661; following snapshot update ID 1,763,700 (+39). Sequence advances from 873,621,608,987 to 873,621,634,102 (+25,115). The snapshot does not reset the update ID.

Boundary best-quote observations also differ across the gap: on 2026-12-15 the last delta reports bid 44,166.60 × 0.001 and ask 44,174.00 × 0, while the following snapshot reports bid 44,159.90 × 8.565 and ask 44,160.00 × 27.124. On 2026-12-17 the last delta reports bid 45,104.00 × 12.316 and ask 45,104.10 × 0.619, while the following snapshot reports bid 45,107.40 × 0.274 and ask 45,107.50 × 8.740. These are boundary snapshots, not a reconstruction of every intermediate book state.\n\nThe exact maximum-age trade match ID is identical between ts and cts on each day. The two clocks therefore identify the same target trade, while their preceding book timestamps differ by only 2 ms on each day.

## Interpretation limits

The retained artifact establishes a long interval between adjacent recorded BTC book events around each target and a following snapshot. It does **not** establish why the interval occurred. In particular, the sequence increments are not proof of missing BTC archive messages, packet loss, an exchange outage, a feed disconnect, or a specific recovery mechanism. The 2026-12-15 update-ID reset and the 2026-12-17 non-reset snapshot are distinct observed boundary patterns and must not be collapsed into one assumed cause.

The artifact's full-day integrity checks reported zero parse errors, missing fields, symbol mismatches, timestamp regressions, cts regressions, sequence regressions, and update-ID regressions; the 2026-12-15 daily report separately counted two reset snapshots. Both full-day audits completed with `ARCHIVE_CLOCK_AUDIT_OK`. Those checks establish file-level consistency, not continuous event delivery.

## Next discriminating experiment

If this question is pursued further, rerun the same two public archive days with a dedicated bounded boundary scan that retains every BTC book event in a narrow interval around each target, including event type, ts, cts, update ID, sequence, and best bid/ask. Compare the complete event list with the current five-neighbor sample and inspect snapshot/update-ID transitions. Keep conclusions observational until independent evidence identifies the cause.

PAPER/research-only. Documentation only; no matching, strategy, thresholds, fills, fees, slippage, live trading, credentials, paid services, new dependencies, or local runtime changes. Draft/unmerged; stacked on Project 2 cycle 161, not `main`.
