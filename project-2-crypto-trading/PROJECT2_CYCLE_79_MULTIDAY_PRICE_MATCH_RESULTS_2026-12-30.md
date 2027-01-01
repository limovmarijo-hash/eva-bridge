# Project 2 — cycle 79: preserve and interpret the cycle 78 multi-day BTC trade/book audit

## Scope and provenance

This note records the actual output of the cycle 78 exact-head GitHub Actions run, rather than treating a green CI result alone as market-data evidence.

- Repository: `limovmarijo-hash/eva-bridge`
- Cycle 78 head: `94a6b076a373212da209229968b526466e28c552`
- Workflow run: `52688218250` (completed successfully; all 15 jobs succeeded)
- Artifact: `bybit-btc-multiday-price-match-cycle78`
- Artifact SHA-256: `569ed64f113a8d38a5b34b6b1b59727003290169d1463379ed4a298e4ad1e232`
- Audit window: UTC 2026-12-18 through 2026-12-20, inclusive (three days)
- Instrument: BTCUSDT; reconstructed visible L2 depth: 200; matching clock: `cts`

The downloaded artifact was independently opened and parsed. Its report status is `MULTI_DAY_TRADE_BOOK_MATCH_AUDIT_OK`; all three daily integrity/range gates and all cross-day chronology checks passed.

## Integrity and coverage

| Measure | Observed |
|---|---:|
| Trade CSV rows | 9,268,542 |
| Valid BTC trades with a preceding book state | 9,268,132 |
| Trades before the first archived book state | 410 |
| Invalid trade rows | 0 |
| Order-book messages | 2,590,263 |
| Order-book deltas | 2,590,257 |
| Full snapshots | 6 |
| Trade GZIP EOF/CRC checks | passed on all days |
| Book ZIP EOF/CRC checks | passed on all days |
| Final snapshot reconciliation | passed on all days |
| Trade timestamp regressions | 0 |
| Book ts/cts regressions | 0 |
| Update-ID gaps/regressions | 0 |
| Sequence regressions | 0 |
| Book parse/missing-field errors | 0 |
| RPI values observed | `0` only; no interpretation assigned |

The three daily coverage counts were:

| UTC day | Trade rows | Matched trades | Before first book | Book messages | Daily gate |
|---|---:|---:|---:|---:|---|
| 2026-12-18 | 4,132,053 | 4,131,967 | 86 | 863,907 | PASS |
| 2026-12-19 | 2,502,978 | 2,502,732 | 246 | 863,118 | PASS |
| 2026-12-20 | 2,633,511 | 2,633,433 | 78 | 863,238 | PASS |

## Descriptive price-presence results

Each denominator below is the corresponding side's trades with a preceding reconstructed book. Percentages are weighted from summed raw counts across the three days; they are not averages of daily percentages.

| Side | Matched trades | Trade price present at any opposite-side book level | Exactly at best opposite price | At or beyond best opposite price |
|---|---:|---:|---:|---:|
| Buy (asks) | 4,617,632 | 4,140,272 (89.6622%) | 1,267,272 (27.4442%) | 4,403,129 (95.3547%) |
| Sell (bids) | 4,650,500 | 4,178,823 (89.8575%) | 1,294,512 (27.8360%) | 4,434,445 (95.3542%) |

For Buy, “at or beyond” means trade price >= the best ask in the preceding reconstructed book. For Sell, it means trade price <= the best bid. “Present at any level” is a separate exact-price membership check. The measures are intentionally not conflated.

## Interpretation limits

These are descriptive comparisons of public historical trade prints against the immediately preceding reconstructed *visible* L2 state, selected by `cts <= trade timestamp`. They are **not** fills, executable opportunities, maker/taker profitability, queue-position estimates, or a trading signal.

The report does not establish:
- that displayed quantity was available to this trade at its actual matching instant;
- queue priority, hidden/RPI liquidity, matching-engine ordering, latency, or market impact;
- that a price equal to or beyond the best opposite quote could have been captured by this strategy;
- profitability after fees, slippage, order placement, or position/risk constraints.

The high “at or beyond best” share therefore must not be interpreted as a fill rate or edge. The next research gate should quantify quote age and event-to-trade timing, and then test sensitivity to stricter freshness windows before any strategy-level interpretation. PAPER only.

## Safety and change boundary

This cycle adds only an audit-results note. It does not change matcher logic, strategy code, data sources, credentials, accounts, live orders, dependencies, secrets, or local Lenovo/EVA runtime. The branch is stacked on cycle 78, Draft/unmerged, and does not target `main`.
