# Project 2 — cycle 163: retain every raw book event around age outliers

Cycle 162 documents the five-neighbor boundary evidence for 2026-12-15 and 2026-12-17. The next discriminating step is to remove the five-event truncation and retain every BTCUSDT snapshot/delta inside a fixed, symmetric 20-second window around each exact maximum-age trade timestamp.

The new scanner reads the temporary public Bybit order-book archive once and independently selects events by transport `ts` and exchange `cts`. Each retained event includes its clock timestamp, signed offset from the target trade, event type, update ID, sequence, and best bid/ask. The two event lists are sorted independently. Raw archives are deleted with the temporary directory; only the bounded JSON reports are uploaded as short-lived workflow artifacts.

The exact target locators are carried forward from the retained cycle 156/157 artifact:

| UTC date | Target trade timestamp (ms) | Trade match ID |
|---|---:|---|
| 2026-12-15 | 1797321270468 | [exact match ID retained in cycle 156/157 artifact] |
| 2026-12-17 | 1797497789029 | [exact match ID retained in cycle 156/157 artifact] |

The match IDs are not reproduced here because the durable cycle 162 report records only the timestamps. The scan records the previously verified locator as supplied to the workflow; no new match selection or matching rule is introduced.

This is a read-only historical data-quality experiment. It does not infer a cause, alter matching, add a freshness SLA, or change strategy, thresholds, fills, fees, slippage, trading behavior, credentials, dependencies, or local runtime. A zero-event result on either clock is reported as `REVIEW_REQUIRED`, not silently treated as a successful scan.

PAPER/research-only. Draft/unmerged; stacked on Project 2 cycle 162, not `main`. Exact-head Python 3.10–3.14 and Windows CI required.
