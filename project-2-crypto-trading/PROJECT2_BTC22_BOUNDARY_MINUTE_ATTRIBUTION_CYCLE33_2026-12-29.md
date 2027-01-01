# Project 2 — cycle 33: attribute the BTC22 03:59/04:00 minute residual

Date: 2026-12-29  
Scope: one historical BTCUSDT USD-M Futures aggregate; checksum-first, PAPER-only.

## Starting evidence

Cycle 32 (PR #283) reconstructed aggTrade \`3644187478\` from all 63 raw trade IDs \`8564282492–8564282554\`. The group spans 42 ms across 04:00:00 UTC, with 2 raw constituents before the boundary and 61 at/after it. The aggregate timestamp equals the first raw timestamp (\`03:59:59.964 UTC\`), while the group quantity is 6.056 BTC. The earlier per-minute review recorded a 03:59/04:00 seller-side residual of -5.917/+5.917 BTC.

## Isolated question

Does the timestamp split of these exact 63 raw constituents account for the observed 03:59 and 04:00 Kline-minus-aggTrades deltas, without extrapolating a universal allocation rule?

## Audit

- Verify SHA-256 sidecars and ZIP CRCs for the BTC22 raw-trade, aggTrades and 1m Kline archives before parsing.
- Reuse the strict raw and aggTrade archive readers and the existing 1m Kline reader.
- Reconstruct the selected aggregate's exact raw-ID range, price, side, quantity and quote quantity.
- Split raw quantity and quote quantity by the 04:00 UTC boundary.
- Independently bucket all aggTrades rows into the two adjacent minutes and compare them with the matching 1m Kline rows.
- Compare observed Kline-minus-aggTrades deltas with the exact predicted transfer from raw constituents timestamped at/after the boundary.
- Report all four metrics (base, quote, taker-buy base, taker-buy quote). If other deltas remain, report \`BOUNDARY_ATTRIBUTION_NOT_EXPLAINED\`; do not force a match.

## Exact-head verification — 2026-12-29

- GitHub Actions push run 52596870908 completed successfully on exact head `67053cc438c1c066b624206b4fb0c3255301198d`.
- Python 3.10–3.14 synthetic tests: PASS; Windows path/regression job: PASS.
- Focused real-archive job: PASS. All three official SHA-256 sidecars and ZIP CRCs passed.
- Raw archive SHA-256: `0ef20f6e8f806750808a7805895025dc3d8f6b08b6da6aeb70a5eb02e5c9f2b3`.
- aggTrades archive SHA-256: `7a712b294c85e78397cb0d7c083b92a6f2bd2f7ef565f27c88b41dbf2b9bbb26`.
- 1m Kline archive SHA-256: `d3d27b257eef2b314270355487e49e2605b32990e132bfda741a3272b1e15c2d`.
- Evidence artifact: `18175868098`; JSON SHA-256: `07708be090c638dd45629371475431bd082d92d7c867664e83253f59e9ac144d`.

### Verified result

The 63 raw constituents split into 2 before and 61 at/after 04:00 UTC:
- Before: 0.139 BTC / 6,370.1754 USDT.
- At/after: 5.917 BTC / 271,167.8262 USDT.
- The aggregate timestamp equals the first raw timestamp; total group span is 42 ms.

For 03:59 and 04:00 UTC, the observed Kline-minus-aggTrades deltas exactly equal the predicted raw-constituent transfer:
- Base: -5.917 / +5.917 BTC.
- Quote: -271,167.8262 / +271,167.8262 USDT.
- Taker-buy base and quote: zero delta on both minutes.

All eight adjacent-minute metric comparisons matched. Result: `BOUNDARY_ATTRIBUTION_MATCHED`.

This explains the full observed residual for this one selected aggregate and its two adjacent minutes. It does not establish a universal Binance timestamp-allocation rule.

Synthetic tests cover exact adjacent-minute attribution, missing IDs, quantity/quote mismatch, missing boundary crossing, >100 ms spans, aggregate timestamp mismatch, unexplained residuals and buyer-aggressor taker-buy handling.

## Interpretation limits and safeguards

A matching result explains only this one selected BTCUSDT aggregate and its two adjacent minutes. It does not establish a general timestamp-allocation rule for all aggregates, dates, symbols or market conditions, and it does not validate any strategy or profitability claim.

Historical/PAPER-only. No API credentials, authenticated endpoints, exchange accounts, orders, funds, live trading, paid services, new dependencies, secrets, or local Lenovo changes. Draft only; no merge to \`main\`.
