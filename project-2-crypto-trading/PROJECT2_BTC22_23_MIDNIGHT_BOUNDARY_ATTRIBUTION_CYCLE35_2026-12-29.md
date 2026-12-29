# Project 2 — cycle 35: verify the BTC22→23 buyer-aggressor midnight group

Date: 2026-12-29  
Scope: one additional historical BTCUSDT USD-M Futures aggregate spanning 2026-12-22 and 2026-12-23 UTC archives.

## Starting evidence

The earlier per-minute review identified aggTrade \`3646835961\` at \`2026-12-22 23:59:59.943 UTC\`, quantity 3.313 BTC, price 48,020.2, buyer-aggressor side (\`is_buyer_maker=false\`), and raw trade IDs \`8571007437–8571007458\`. The adjacent-day Kline-minus-aggTrades residual is -3.295/+3.295 BTC and -158,226.559/+158,226.559 USDT.

## Isolated question

Do the exact raw constituents split across the 2026-12-22 and 2026-12-23 archives account for both the total-volume and taker-buy midnight residuals?

## Audit design

- Validate consecutive day arguments and an exact midnight-UTC boundary.
- Verify official SHA-256 sidecars and ZIP CRCs for both days' raw-trades, aggTrades and 1m Kline archives.
- Use the strict raw and aggTrade archive readers for both days; combine selected raw rows in trade-ID order.
- Reconstruct the one aggregate and compute aggregate totals for 23:59 and 00:00 from both aggTrades archives.
- Compare both Kline rows with the corresponding aggregate-minute totals.
- Use the cross-day attribution checker to compare raw constituent allocation with the aggregate's actual timestamp minute.
- Preserve a valid \`BOUNDARY_ATTRIBUTION_NOT_EXPLAINED\` result if the group does not explain the deltas.

## Additional buyer-aggressor regression

The synthetic suite now explicitly checks the buyer-aggressor case: the same boundary split must transfer taker-buy base and quote volume as well as total base and quote volume. It also retains the seller-aggressor case, timestamp-bucket variation, missing IDs, duplicate aggregate, date/boundary validation and unexplained-residual tests.

## Safety and interpretation

This is one additional group, not a population-wide conclusion. No strategy changes, interpolation, live trading, credentials, exchange account, paid service, new dependency, secret or local Lenovo change. Draft only; no merge to \`main\`.
