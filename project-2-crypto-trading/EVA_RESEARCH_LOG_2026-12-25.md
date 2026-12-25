# EVA Crypto Research Log — 2026-12-25

## Prior-artifact audit

Read from the default branch before selecting today's work:
- `PROJECT2_CONTEXT.md` (blob SHA `3a3aa6ccd012ffc0fe7c7c37572a18652c6aa384`)
- `EVA_RESEARCH_LOG_2026-12-22.md` (blob SHA `2be431f7a3a73cf5e4d9e5ee572ec31b9056c308`)
- `eva_funding_fill_replay_v1.py` (blob SHA `1472e7dc5659a7815475b118ea8d244d76f6fbc7`)
- `test_eva_funding_fill_replay_v1.py` (blob SHA `57b31c10e9caa2a145980229e714e5f4bce276b3`)

Preserved distinct research tracks: TICK/RISING/MICRO MOVEMENT, H1 signed aggressive flow, M1 order-book/market making, F1 funding/basis, and public-wallet/copy-trading. No historical strategy result was promoted.

## New source verification — 2026-12-25

### Binance public-data reliability

Official repository documentation confirms:
- USD-M futures aggTrades archives contain aggregate trade ID, price, quantity, first/last underlying trade IDs, timestamp, and buyer-maker flag.
- Daily archives and optional SHA-256 checksum downloads are supported by the official downloader.
- Spot timestamps changed to microseconds from 2025-01-01; do not apply that rule to USD-M futures. Keep parser timestamp units market-specific.

Sources:
- https://github.com/binance/binance-public-data
- https://github.com/binance/binance-public-data/blob/master/python/README.md

New operational warnings from current repository issues:
- Issue #563, opened 2026-12-15 and still shown as Backlog in the current lookup, reports USD-M daily raw-trades archives delayed by about one day since 2026-12-12. This is a user-reported issue, not an official service-level guarantee. A downloader must probe exact object/checksum availability and record retrieval time; never assume yesterday's file exists.
- Issue #525 reports the USD-M/COIN-M derived aggTrades and kline files for 2026-10-28 missing even though raw trades were present; comments in November say the monthly aggTrades archive also omitted the date. Treat this as a known gap candidate and independently reconcile raw trade IDs before accepting continuous coverage. Do not silently fill this date or synthesize aggTrades without exact equivalence validation.

Sources:
- https://github.com/binance/binance-public-data/issues/563
- https://github.com/binance/binance-public-data/issues/525

### Hyperliquid public account evidence

Official Info API documentation continues to state that userFillsByTime is capped at 2,000 records per response and only the latest 10,000 fills are available. Fills are not a complete account return record. Reconcile funding, non-funding ledger updates, transfers, account value history and TWAP slices before estimating account performance.

Source:
- https://hyperliquid.gitbook.io/Hyperliquid-docs/for-developers/api/info-endpoint

## Research evidence: maker adverse selection

A 2025 live Binance BTC perpetual experiment, published as arXiv:2502.18625 and later revised as an SSRN paper, reports a negative relationship between maker fill likelihood and subsequent short-term returns. It also reports that taker strategies face the hurdle of taker fees, and identifies conditional contrarian "Reversals" as a potentially viable exception in its own experimental setting.

A separate May 2, 2026 SSRN working paper on BTC perpetuals reports that sell pressure relative to near-touch bid depth and liquidity fragility is more informative about passive-buy toxicity than raw directional flow alone. This is a working paper, not independent proof of a tradable strategy.

Research implications:
1. Do not model a passive order as filled merely because price touched its limit.
2. Fill probability and post-fill markout must be measured jointly; conditioning on fills creates adverse-selection bias.
3. For passive-buy tests, compare recent aggressive sell notional with executable near-touch bid depth and test whether the book absorbs or retreats.
4. Require queue-position, cancellations, latency and conservative fill assumptions before claiming maker profitability.
5. Trade-only aggTrades can estimate signed aggressive flow, but cannot provide L2 OFI, microprice, queue position or maker fill probability.

Sources:
- https://arxiv.org/abs/2502.18625
- https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6693260

## Code audit: funding fill replay v1

The fetched source confirms universal binary-float epsilon logic:
- `abs(qty) < 1e-12` snaps a position to zero irrespective of instrument lot size.
- reduce-only validation permits an over-close up to the same fixed epsilon.
- The model uses float quantities and prices and carries no instrument-specific quantity step/contract multiplier metadata.

This is a genuine precision-model limitation. Its economic impact for standard BTC/SOL lot sizes has not been quantified from exchange instrument metadata in this run. Preserve v1 unchanged; a future v2 should use Decimal or integer lot units with explicit venue/instrument quantity increments and contract multipliers, and tests at exact lot boundaries plus one-lot over-close. Do not imply that v1's existing 14 tests cover this edge.

## Data acquisition attempt and result

Attempted a direct HTTPS request from the available compute runtime to:
`https://data.binance.vision/data/futures/um/daily/aggTrades/BTCUSDT/BTCUSDT-aggTrades-2026-12-23.zip.CHECKSUM`

The request failed before HTTP response with DNS resolution error: `Temporary failure in name resolution`. Therefore:
- no archive or checksum was downloaded;
- no BTCUSDT or SOLUSDT rows were loaded;
- no timestamp/ID coverage or gaps were measured;
- no market backtest, markout, wallet audit or PnL calculation was run.

This is a runtime network/DNS limitation observed in this run, not evidence that Binance's endpoint itself is unavailable. Web search was available and used for current public documentation/issues.

## Next falsification-oriented work

1. Retry exact per-file checksum probes for BTCUSDT and SOLUSDT USD-M aggTrades on a fixed, completed UTC date; capture HTTP status, retrieval timestamp and checksum before downloading.
2. If aggTrades are available, validate ZIP integrity, SHA-256, schema, monotonic aggregate IDs, timestamp range, duplicate IDs and missing UTC intervals. Do not infer L2 features from trades.
3. Acquire synchronized L2 snapshots/deltas from a documented source before any passive execution simulation; verify sequence continuity and snapshot resynchronization.
4. Test maker fill probability versus post-fill markout jointly, with conservative queue assumptions, and compare with taker net markouts under measured spread and fee schedules.
5. Keep the 2026-10-28 known archive gap and recent publication delay in the data-quality manifest.

## Status

Documentation and source-code audit only. No new market dataset, no backtest, and no PnL result. No strategy is validated or declared profitable. PAPER-only; no live orders, funded activity or trading API secrets.
