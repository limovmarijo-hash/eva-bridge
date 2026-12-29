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

## Tests

Synthetic tests cover a true midnight-spanning group, exact predicted transfer, unexplained residuals, missing raw IDs, duplicate target aggregate, non-consecutive days and non-midnight boundaries.

## Safety and interpretation

This is one additional group, not a population-wide conclusion. No strategy changes, interpolation, live trading, credentials, exchange account, paid service, new dependency, secret or local Lenovo change. Draft only; no merge to \`main\`.
