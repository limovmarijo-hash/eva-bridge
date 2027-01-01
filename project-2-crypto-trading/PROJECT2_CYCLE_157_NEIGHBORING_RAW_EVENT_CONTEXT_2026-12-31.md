# Project 2 — cycle 157: retain bounded neighboring raw events for age outliers

Cycle 156 independently reran the archive clock audit for 2026-12-15 and 2026-12-17. Both reports passed integrity/schema/chronology checks, but the workflow artifact preserved only aggregate statistics and event locators; the temporary raw archives were deleted before neighboring records could be inspected.

This cycle adds a bounded, read-only context extraction around the exact maximum-age trade match. It records the target trade, up to five preceding and following BTC trades, and up to five preceding-or-at-target and following order-book messages for both transport `ts` and exchange `cts`. Book context is limited to event metadata and the best bid/ask level; full archives remain temporary and are not retained.

The extraction does not infer a cause, alter the preceding-message matching rule, or impose a freshness SLA. It is intended to distinguish observable event gaps, reset boundaries, and ordinary neighboring updates before any interpretation. Synthetic tests cover exact trade matching, bounded neighbors, foreign-symbol exclusion, and the two independent book clocks.

PAPER/research-only. No strategy, thresholds, fills, fees, slippage, live trading, exchange accounts, credentials, secrets, paid services, new dependencies or local Lenovo/EVA runtime changed. Draft/unmerged; stacked on Project 2 cycle 156, not `main`. Exact-head Python 3.10–3.14 and Windows CI required.
