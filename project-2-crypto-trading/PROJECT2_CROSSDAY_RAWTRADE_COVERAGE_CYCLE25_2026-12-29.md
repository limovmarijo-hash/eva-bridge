# Project 2 — cross-day raw/aggregate ID-range coverage audit (cycle 25)

Date: 2026-12-29  
Scope: historical BTCUSDT archive evidence only; PAPER-only.

## Why this is the next useful check

Cycle 18 exposed 29 BTCUSDT raw-trade rows outside the aggregate ID ranges in their own UTC-day aggTrades archives. All 29 were classified as before the first same-day aggregate range:
- 2026-12-15: 1
- 2026-12-21: 6
- 2026-12-22: 1
- 2026-12-23: 21

The same-day classification alone does not answer whether these IDs are covered by the immediately preceding UTC day's aggTrades archive. The next bounded test is therefore to compare each exact raw ID against the prior day's aggregate first/last ID ranges.

## Method

- Recreate the existing four same-day crosswalk reports from official public USD-M raw-trades and aggTrades archives.
- Verify every downloaded ZIP against its official SHA-256 sidecar before parsing; the existing archive parser also validates member identity, schema, ZIP CRC, and ordering.
- For each raw date, scan the immediately preceding day's checksum-verified BTCUSDT aggTrades archive.
- Match only exact raw trade IDs against each aggregate's inclusive first_trade_id..last_trade_id range.
- Report exact covered IDs and aggregate row metadata, plus any IDs not covered by the previous day's ranges.
- Keep the existing same-day coverage gate unchanged. This audit is additive and does not infer RPI, ADL, insurance-fund, liquidation, missing data, or corruption.

## Interpretation boundary

A match means only that the raw ID lies inside a preceding-day aggregate's published ID range. It supports a daily archive-boundary partition explanation, but is not by itself proof of the constituent trade's timestamp allocation or a per-trade type. Any unmatched IDs remain unclassified.

## Verification

Exact-head CI is pending. No result is claimed until the five-version Python matrix, Windows path-guard job, and focused four-day cross-day archive audit complete successfully.

No API credentials or authenticated endpoints, no live trading, funds, paid services, new dependencies, strategy changes, main, or stable runtime changes. Draft only; no merge.
