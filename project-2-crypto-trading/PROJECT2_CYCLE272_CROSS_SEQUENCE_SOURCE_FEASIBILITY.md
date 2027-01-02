# Project 2 — cycle 272: historical cross-sequence source feasibility

**Assessment date:** 2027-01-02  
**Scope:** public Bybit Linear BTCUSDT/SOLUSDT market data; historical/PAPER research only.

## Decision

The cycle-271 trade-archive audit is a valid integrity/schema gate, but it does not unlock deterministic event-by-event synchronization between historical trades and L2 book updates. The public V5 recent-trades endpoint exposes a `seq` field described by Bybit as the cross sequence, but its documented purpose and request shape are for *recent* trades, with a maximum page size of 1,000 for non-Spot categories. The documented request parameters contain no historical start/end time or cursor parameter.

Therefore, the documented recent-trades endpoint is not a demonstrated backfill source for the eight daily historical archives audited in cycle 271 (9,726,640 trade rows). Do not join the 1,000 recent records to multi-day historical L2 data and do not infer missing sequence values from timestamps, trade IDs, row order, or nearest-neighbour matching.

## Evidence

1. **Historical trade CSV:** cycle 271 pins the exact CSV schema, including the trailing `RPI` field. It contains timestamp, symbol, side, size, price, tick direction, trade match ID and notional fields, but no V5 cross-sequence field. The cycle-271 audit is deliberately limited to archive integrity and aggregate characteristics.
2. **Official recent-trades API:** Bybit's V5 `Get Recent Public Trades` documentation describes the endpoint as querying recent public trading history. For non-Spot categories the documented `limit` range is 1–1,000. The response includes `seq`, explicitly described as the cross sequence. The documented request parameters are category, symbol, option-specific filters and limit; no historical time-range or pagination cursor is documented.
3. **Boundary of the evidence:** this establishes that sequence is exposed in the recent-trades API response, not that it is available for historical CSV archives or that the recent endpoint can reconstruct past days.

Official source: https://bybit-exchange.github.io/docs/v5/market/recent-trade

## Consequences for research

- Keep the 2026-12-30 candidate holdout locked and 2026-12-31 data-quality-only.
- Keep cycle 271 classified as archive integrity/schema validation only.
- Do not claim deterministic trade/book event ordering, OFI synchronization, signal validity, markout, execution quality or profitability from these archives.
- Do not add a strategy, tune thresholds, run a fill simulation, access account endpoints, use credentials, introduce paid data, or alter the local runtime.
- Treat a future public WebSocket capture that records both book and trade sequence values as a separate prospective data-collection study. It cannot retroactively repair historical days and is not authorized by this document.

## Next admissible research gate

Before any synchronized trade/book analysis, identify a free, reproducible historical source that supplies compatible cross-sequence identifiers for both streams over the *same* dates and instruments. Verify its schema and provenance on a small, non-holdout sample first. If no such source is found, preserve the current no-go boundary and continue only with analyses that do not require deterministic event ordering.

## Verification status

Documentation-only decision record. No data downloaded, no holdout opened, no runtime or strategy code changed, and no claim of historical sequence recovery is made. Draft/unmerged; stacked on Project 2 cycle 271 (#849). No merge to main.
