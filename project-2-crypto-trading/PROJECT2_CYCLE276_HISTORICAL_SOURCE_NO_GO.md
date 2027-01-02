# Project 2 — cycle 276: preserve the historical data no-go boundary

## Purpose

Close the current free historical-source screening loop after cycles 271–275. This is a source-capability decision only. It does not relax the cycle-272 preregistration or authorize feature calculations, strategy changes, or collection of new market data.

## Required historical contract

A candidate for the existing BTCUSDT/SOLUSDT Bybit Linear study must provide, in the same historical time-aligned records:

- trade and order-book cross-sequence identifiers sufficient to establish event ordering;
- exact decimal price and quantity representation;
- RPI provenance so RPI prints can be excluded from signed aggressive notional and reported separately;
- the preregistered 200-level book depth;
- independently verifiable coverage for the pinned training dates 2026-12-26 through 2026-12-29.

The 2026-12-30 candidate holdout remains locked. 2026-12-31 remains data-quality-only.

## Evidence reviewed

| Candidate | Positive properties | Blocking gap | Decision |
|---|---|---|---|
| Official Bybit public trade CSV + historical order-book archive | Public historical trades; 200-level Bybit book archive; book messages retain cross sequence | The historical trade CSV schema used in cycle 271 does not provide the trade cross-sequence field or the required RPI flag. The book sequence alone cannot synchronize trades to book events. | Not a valid deterministic cross-sequence pair. |
| Official Bybit V5 recent-trade API | Current response schema lists string price/size and cross-sequence `seq`; it also still lists the legacy `isRPITrade` field | The endpoint is recent-only, with a maximum page size of 1,000 for non-Spot categories and no historical time-range pagination for backfilling the pinned archive dates. Importantly, current official documentation marks `isRPITrade` as **Deprecated**. Its presence in the schema/example is not a dependable, non-deprecated RPI-provenance guarantee for this study. | Not a historical backfill source; do not rely on the deprecated field as a durable provenance contract. |
| Goooddy `crypto-lob-stream` v2 | Separate Bybit Linear trades and depth updates | Published schema omits both trade and book cross-sequence fields, uses float64 price/quantity columns, and does not preserve the required exact wire decimals. | Rejected in cycle 274. |
| CryptoHFTData Bybit Futures archive | Public hourly archive; exact decimal strings; order-book cross sequence | Published trade schema omits trade `seq` and RPI provenance; book feed is 50 levels per side, not the preregistered 200 levels. Exact target-cell coverage was not independently verified. | Rejected in cycle 275. |
| Monte Bybit market-data feed | Documentation describes trade cross sequence and a merged multi-depth book; RPI trades are flagged | Explicitly documented as live-only. Book updates are time-conflated across depth lanes, so intermediate book events are suppressed. It is not a historical archive for the pinned dates and cannot replace the preregistered 200-level event stream. | Not eligible for this historical study. |

## Decision

**No eligible free historical source has been established among the candidates reviewed in cycles 271–276.** Do not calculate cycle-272/273 historical outcomes from an incomplete source, infer missing sequence values from timestamps or trade IDs, or substitute a 50-level or time-conflated feed for the preregistered 200-level book.

The correct current result is a data-availability no-go, not a strategy-performance result. Preserve the existing PAPER-only boundary and do not claim that the strategy passed or failed the preregistered test.

## Next admissible work

1. Keep the existing source-feasibility and integrity evidence.
2. Do not download large archives or inspect the locked holdout while no valid synchronized source exists.
3. Resume historical feature calculations only if a candidate preserves every required field and its BTCUSDT/SOLUSDT target-date coverage is independently sample-verified before any outcome calculation.
4. Treat any future live capture as a separately preregistered prospective study; it cannot backfill the already-pinned historical training dates.

## Primary references

- [Bybit V5 Get Recent Public Trades](https://bybit-exchange.github.io/docs/v5/market/recent-trade) — lists `seq` and string price/size; the current schema marks `isRPITrade` as deprecated and documents the recent endpoint pagination limits.
- [Bybit Historical Market Data](https://www.cryptohftdata.com/exchanges/bybit) — describes official public archive depth and the independent archive's 50-level coverage.
- [CryptoHFTData Bybit wire-format mapping](https://www.cryptohftdata.com/docs/wire-format-bybit) — source schema mapping reviewed in cycle 275.
- [Monte Bybit Market Data](https://www.monte.trade/venues/market-data/bybit) — explicitly live-only; documents retained `sourceSequence` and time-conflated book lanes.
- [Bybit historical order-book reconstruction notes](https://github.com/MaxGnesi/systematic-trading-notes/blob/master/lectures/extended/24-the-order-book/lecture.md) — documents the public `ob200` archive and its historical coverage window.

## Scope and safety

Documentation-only decision record. No dataset files downloaded, no market-data capture, no strategy calculations, no holdout access, no fill simulation, no threshold tuning, no live trading, no credentials, no paid data, no new dependencies, and no local runtime changes. No merge to main.

Draft/unmerged; stacked directly on Project 2 cycle 275 (#862).
