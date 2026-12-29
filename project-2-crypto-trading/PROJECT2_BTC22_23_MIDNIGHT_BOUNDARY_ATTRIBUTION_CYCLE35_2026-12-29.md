# Project 2 — cycle 35: verify the BTC22→23 buyer-aggressor midnight group

Date: 2026-12-29  
Scope: one additional historical BTCUSDT USD-M Futures aggregate spanning 2026-12-22 and 2026-12-23 UTC archives.

## Starting evidence

The earlier per-minute review identified aggTrade `3646835961` at `2026-12-22 23:59:59.943 UTC`, quantity 3.313 BTC, price 48,020.2, buyer-aggressor side (`is_buyer_maker=false`), and raw trade IDs `8571007437–8571007458`. The adjacent-day Kline-minus-aggTrades residual is -3.295/+3.295 BTC and -158,226.559/+158,226.559 USDT.

## Isolated question

Do the exact raw constituents split across the 2026-12-22 and 2026-12-23 archives account for both the total-volume and taker-buy midnight residuals?

## Audit design

- Validate consecutive day arguments and an exact midnight-UTC boundary.
- Verify official SHA-256 sidecars and ZIP CRCs for both days' raw-trades, aggTrades and 1m Kline archives.
- Use the strict raw and aggTrade archive readers for both days; combine selected raw rows in trade-ID order.
- Reconstruct the one aggregate and compute aggregate totals for 23:59 and 00:00 from both aggTrades archives.
- Compare both Kline rows with the corresponding aggregate-minute totals.
- Use the cross-day attribution checker to compare raw constituent allocation with the aggregate's actual timestamp minute.
- Preserve a valid `BOUNDARY_ATTRIBUTION_NOT_EXPLAINED` result if the group does not explain the deltas.

## Additional buyer-aggressor regression

The synthetic suite now explicitly checks the buyer-aggressor case: the same boundary split must transfer taker-buy base and quote volume as well as total base and quote volume. It also retains the seller-aggressor case, timestamp-bucket variation, missing IDs, duplicate aggregate, date/boundary validation and unexplained-residual tests.

## Exact-head verification — 2026-12-29

- Exact code head: \`138fd0c7ba224e9cecd5fffd22e600664fe2abaa\`.
- GitHub Actions push run \`52600351926\`: all seven jobs passed (Python 3.10–3.14, Windows, real-archive audit).
- All six official SHA-256 sidecars and ZIP CRCs passed.
- Raw archive SHA-256: 2026-12-22 \`0ef20f6e8f806750808a7805895025dc3d8f6b08b6da6aeb70a5eb02e5c9f2b3\`; 2026-12-23 \`bf3109558aa3d5ef992a82a3d5591642953dfc57e9e1db0dbaeb189ee697bbf7\`.
- aggTrades archive SHA-256: 2026-12-22 \`7a712b294c85e78397cb0d7c083b92a6f2bd2f7ef565f27c88b41dbf2b9bbb26\`; 2026-12-23 \`4c23856c2cd73c5caeb3f2d51f1ab3a075bba678a4bbf8803faa41641c96abe6\`.
- 1m Kline archive SHA-256: 2026-12-22 \`d3d27b257eef2b314270355487e49e2605b32990e132bfda741a3272b1e15c2d\`; 2026-12-23 \`89fe625c949015fd28d7eb203ec7ff3819ed02b60f451ded8ddd9f0387a5f3a0\`.
- Evidence artifact: \`18178296616\`; JSON SHA-256: \`200f5fb032a5ce53a4b0b776feb2bad8536a2c9092669227711790e6be1936eb\`.

### Verified result

The 22 raw constituents split into 1 before and 21 at/after midnight:
- Before: 0.018 BTC / 864.3636 USDT.
- At/after: 3.295 BTC / 158,226.5590 USDT.
- Group span: 82 ms. Aggregate timestamp equals the first raw timestamp and is within the raw group.
- The aggregate is buyer-aggressor (\`buyer_maker=false\`).

Observed and predicted 23:59/00:00 Kline-minus-aggTrades deltas match:
- Base: -3.295 / +3.295 BTC.
- Quote: -158,226.5590 / +158,226.5590 USDT.
- Taker-buy base: -3.295 / +3.295 BTC.
- Taker-buy quote: -158,226.5590 / +158,226.5590 USDT.

All eight adjacent-minute metric comparisons matched. Result: \`BOUNDARY_ATTRIBUTION_MATCHED\`.

This is a third individually reconstructed boundary group. It does not establish a universal rule or validate a trading strategy.

## Safety and interpretation

This is one additional group, not a population-wide conclusion. No strategy changes, interpolation, live trading, credentials, exchange account, paid service, new dependency, secret or local Lenovo change. Draft only; no merge to `main`.
