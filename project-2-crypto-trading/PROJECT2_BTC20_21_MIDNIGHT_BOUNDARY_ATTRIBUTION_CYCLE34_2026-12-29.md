# Project 2 — cycle 34: verify the BTC20→21 UTC-midnight boundary group

Date: 2026-12-29  
Scope: one additional historical BTCUSDT USD-M Futures aggregate spanning two UTC-day archives.

## Starting evidence

The earlier 2026-12-28 per-minute review identified aggTrade \`3641938655\` at \`2026-12-20 23:59:59.976 UTC\`, quantity 0.216 BTC, price 46,418.3, seller-aggressor side, and raw trade IDs \`8558348381–8558348387\`. The adjacent-day Kline-minus-aggTrades residual is -0.214/+0.214 BTC. Unlike cycle 33's 04:00 same-day group, this group may require raw and aggTrade rows from both UTC-day archives.

## Isolated question

Do the exact raw constituents split across 2026-12-20 and 2026-12-21 account for the observed 23:59/00:00 Kline-minus-aggTrades deltas?

## Audit design

- Validate consecutive day arguments and an exact midnight-UTC boundary.
- Verify official SHA-256 sidecars and ZIP CRCs for both days' raw-trades, aggTrades and 1m Kline archives.
- Use the strict raw and aggTrade archive readers for both days; combine selected raw rows in trade-ID order.
- Reconstruct the one aggregate and compute aggregate totals for 23:59 and 00:00 from both aggTrades archives.
- Compare both Kline rows with the corresponding aggregate-minute totals.
- Reuse the cycle-33 exact Decimal attribution checker for all four metrics.
- If the residual is not fully explained, preserve \`BOUNDARY_ATTRIBUTION_NOT_EXPLAINED\`; do not force a match.

## Exact-head verification — 2026-12-29

- Final code head: `9e1a8c21e425f77e4f3aefe3afc4f11f3008306d`.
- Push run `52599660065` and PR run `52599668725`: all seven jobs passed in each run (Python 3.10–3.14, Windows, real-archive audit).
- All six official SHA-256 sidecars and ZIP CRCs passed.
- Raw archive SHA-256: 2026-12-20 `81d5735908e009291d906b8286d7b4702f6d1ace19bce167bfaac38936dfadc7`; 2026-12-21 `db12f9d46988f6dacc11e2a94d77d9d61d210bc4d1131dfbb7a925eb81082b9b`.
- aggTrades archive SHA-256: 2026-12-20 `b6dce9bbbaf67900b5db659c8e03a574c3b6348633134a2fa690b39486fd2d65`; 2026-12-21 `8d8a4a4b9c2b05fd939a328f2b0b0d378220faa84fca4d78702404e04b43eb48`.
- 1m Kline archive SHA-256: 2026-12-20 `b4a2a8a12fcbeaf1b2c9789c93a8d91ed76acf103b0c39c258be58e9eee8888e`; 2026-12-21 `f9afe68013698a02dee3face337609392f46848900fe56c701ca3492d138b4b0`.
- Evidence artifact: `18176399755`; JSON SHA-256: `dda62093534638afd633cd0af9a40d07e3191408b8402fcc44d9042593f59b04`.

### Verified result

The 7 raw constituents split into 1 before and 6 at/after midnight:
- Before: 0.002 BTC / 92.8366 USDT.
- At/after: 0.214 BTC / 9,933.5162 USDT.
- Group span: 88 ms. Aggregate timestamp equals the first raw timestamp and lies in the preceding minute.

Observed and predicted 23:59/00:00 Kline-minus-aggTrades deltas match:
- Base: -0.214 / +0.214 BTC.
- Quote: -9,933.5162 / +9,933.5162 USDT.
- Taker-buy base and quote: zero delta on both minutes.

All eight adjacent-minute metric comparisons matched. Result: `BOUNDARY_ATTRIBUTION_MATCHED`.

An earlier synthetic test attempt used timestamps based on the Unix epoch rather than the stated 2026 archive dates. The exact CI logs exposed the fixture defect; fixtures were corrected and the final exact-head tests passed. No production behavior was changed to suppress a failure.

Synthetic tests cover a true midnight-spanning group, exact predicted transfer, unexplained residuals, missing raw IDs, duplicate target aggregate, non-consecutive days, non-midnight boundaries, a timestamp differing within the same minute, and a group that does not cross the boundary.

## Safety and interpretation

This is one additional group, not a population-wide conclusion. No strategy changes, interpolation, live trading, credentials, exchange account, paid service, new dependency, secret or local Lenovo change. Draft only; no merge to \`main\`.
