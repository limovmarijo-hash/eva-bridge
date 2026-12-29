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
- Preserve \`BOUNDARY_ATTRIBUTION_NOT_EXPLAINED\` when candidates do not account for the full residual.

## Tests

Synthetic tests include multiple simultaneous groups, seller- and buyer-aggressor side handling, all four metrics, unexplained residuals, missing raw IDs, overlapping ranges, exact-minute validation and >100 ms candidate groups.

## Safety and interpretation

This is a one-minute SOL control, not a trading signal or strategy validation. No live trading, credentials, exchange account, paid service, new dependency, secret or local Lenovo change. Draft only; no merge to \`main\`.
