# Project 2 — cycle 163: retain every raw book event around age outliers

Cycle 162 documents the five-neighbor boundary evidence for 2026-12-15 and 2026-12-17. The next discriminating step is to remove the five-event truncation and retain every BTCUSDT snapshot/delta inside a fixed, symmetric 20-second window around each exact maximum-age trade timestamp.

The new scanner reads the temporary public Bybit order-book archive once and independently selects events by transport `ts` and exchange `cts`. Each retained event includes its clock timestamp, signed offset from the target trade, event type, update ID, sequence, and best bid/ask. The two event lists are sorted independently. Raw archives are deleted with the temporary directory; only the bounded JSON reports are uploaded as short-lived workflow artifacts.

The exact target locators are carried forward from the retained cycle 156/157 artifact:

| UTC date | Target trade timestamp (ms) |
|---|---:|
| 2026-12-15 | 1797321270468 |
| 2026-12-17 | 1797497789029 |

The durable cycle 162 report records the exact target timestamps but not the match IDs. This scan uses those previously verified timestamps as locators; it does not select a new trade or introduce a matching rule.

This is a read-only historical data-quality experiment. It does not infer a cause, alter matching, add a freshness SLA, or change strategy, thresholds, fills, fees, slippage, trading behavior, credentials, dependencies, or local runtime. A zero-event result on either clock is reported as `REVIEW_REQUIRED`, not silently treated as a successful scan.

PAPER/research-only. Draft/unmerged; stacked on Project 2 cycle 162, not `main`. Exact-head Python 3.10–3.14 and Windows CI required.


## Verified archive results

GitHub Actions run `52956525731` completed the two public Bybit archive scans successfully. The short-lived artifact contains both bounded JSON reports:

| UTC date | Downloaded archive bytes | SHA-256 | Events in `ts` window | Events in `cts` window |
|---|---:|---|---:|---:|
| 2026-12-15 | 306,745,546 | `b1fbd0870ffb8a232f092da45a48a49f354acea4dddfca1c91439e3214ddef1b` | 283 | 283 |
| 2026-12-17 | 272,542,240 | `8afdc5faaf1eb7c75804120eed75fb6d018157151ea351cb5a2067c3a5e778bc` | 362 | 362 |

Each clock window contains one snapshot and respectively 282 or 361 deltas. Both clocks independently identify the same nearest-event bracket on each date:

| UTC date | Clock | Last event before trade | First event after trade | Gap | Sequence increment | Update-ID transition |
|---|---|---:|---:|---:|---:|---|
| 2026-12-15 | `ts` | -11,873 ms | +20 ms | 11,893 ms | +72,713 | 22,476,075 → 1 |
| 2026-12-15 | `cts` | -11,875 ms | +17 ms | 11,892 ms | +72,713 | 22,476,075 → 1 |
| 2026-12-17 | `ts` | -3,646 ms | +255 ms | 3,901 ms | +25,115 | 1,763,661 → 1,763,700 |
| 2026-12-17 | `cts` | -3,648 ms | +251 ms | 3,899 ms | +25,115 | 1,763,661 → 1,763,700 |

The scan found no additional BTCUSDT snapshot or delta inside either previously observed gap. The 2026-12-15 following snapshot is an update-ID reset; the 2026-12-17 following snapshot is not. Sequence advances across both gaps, but this alone does not establish a cause or prove that intermediate exchange messages were lost.

The exact scan job passed; the synthetic suite passed on Python 3.10–3.14 and Windows. The raw archives were held only in the CI temporary workspace and are not in the artifact. The artifact contains the bounded reports only.
