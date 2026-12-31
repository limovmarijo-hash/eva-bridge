# Project 2 — cycle 36: inspect all SOL20 aggregate groups at 14:02 UTC

Date: 2026-12-29  
Scope: one SOLUSDT 1m boundary and every aggTrade candidate within ±100 ms.

## Starting evidence

The 2026-12-28 discrepancy review found a SOLUSDT Kline-minus-aggTrades residual of -377.12/+377.12 SOL across 2026-12-20 14:01/14:02 UTC. Several large aggregate rows appear near the boundary, but no single top row equals the residual. This is a useful control after three BTC boundary groups were individually reconstructed.

## Isolated question

Do all aggTrade groups timestamped within 100 ms of the 14:02 UTC boundary, when expanded to raw trades, collectively explain the observed four-metric Kline-minus-aggTrades deltas?

## Audit design

- Verify SHA-256 sidecars and ZIP CRCs for SOLUSDT raw trades, aggTrades and 1m Klines for 2026-12-20.
- Scan all aggTrades in both adjacent minutes and collect every candidate with timestamp within ±100 ms of 14:02.
- Reconstruct each candidate's full raw trade-ID range; validate IDs, price, side, quantity and quote quantity.
- Identify which candidate groups truly cross the minute boundary and split their raw base/quote volume by minute.
- Sum predicted transfers across all crossing groups and compare with observed deltas for base, quote, taker-buy base and taker-buy quote.
- Preserve `BOUNDARY_ATTRIBUTION_NOT_EXPLAINED` when candidates do not account for the full residual.

## Tests

Synthetic tests include multiple simultaneous groups, seller- and buyer-aggressor side handling, all four metrics, unexplained residuals, missing raw IDs, overlapping ranges, exact-minute validation and >100 ms candidate groups.

## Exact-head verification — 2026-12-29

- Exact code head: \`9d517bf689e5f8300b3986528d01bbb75d2e1c57\`.
- GitHub Actions push run \`52601736211\`: all seven jobs passed (Python 3.10–3.14, Windows, real-archive audit).
- All three official SHA-256 sidecars and ZIP CRCs passed.
- Raw archive SHA-256: \`65d52543316130d02be2bcc5540a10eca8d5cf8fc731ab7c6f8d13bf0f5503ef\`.
- aggTrades archive SHA-256: \`624c73dc2c10efc3293f728e1968203baf6a83f42c479ed59d129242a0e597bd\`.
- 1m Kline archive SHA-256: \`c7a93349d54dcce60ea5e0b4ed6fe480d5001bf4e8194832ad5b2731bbaeb298\`.
- Evidence artifact: \`18179391947\`; JSON SHA-256: \`2085ce947181f2b40728b2d3967c8702541618cdcde428c17bc65b7f99035bdc\`.

### Verified result

Two aggregate rows fell within the ±100 ms candidate window; one actually crossed the boundary:
- aggTrade \`1124091901\`: one raw trade, 3.28 SOL, no boundary crossing; excluded from predicted transfer.
- aggTrade \`1124091902\`: 11 raw constituents, 397.12 SOL total, price 60.23, seller-aggressor side; group spans 96 ms.
- Before 14:02: 2 raw trades, 20.00 SOL / 1,204.6000 USDT.
- At/after 14:02: 9 raw trades, 377.12 SOL / 22,713.9376 USDT.
- Aggregate timestamp equals the first raw timestamp and assigns all 397.12 SOL to 14:01.

Observed and predicted 14:01/14:02 Kline-minus-aggTrades deltas match:
- Base: -377.12 / +377.12 SOL.
- Quote: -22,713.9376 / +22,713.9376 USDT.
- Taker-buy base and quote: zero delta on both minutes.

All eight adjacent-minute metric comparisons matched. Result: \`BOUNDARY_ATTRIBUTION_MATCHED\`.

This verifies the same 100 ms constituent-allocation mechanism for this one SOL boundary, not a universal rule for all symbols or intervals.

## Safety and interpretation

This is a one-minute SOL control, not a trading signal or strategy validation. No live trading, credentials, exchange account, paid service, new dependency, secret or local Lenovo change. Draft only; no merge to `main`.
