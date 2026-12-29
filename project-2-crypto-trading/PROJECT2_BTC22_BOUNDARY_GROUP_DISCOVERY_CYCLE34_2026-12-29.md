# Project 2 — cycle 34: discover additional BTC22 minute-boundary aggregates

Date: 2026-12-29  
Builds on PR #284 / cycle 33.

## Starting evidence

Cycle 33 independently verified that the 63 raw constituents of aggTrade 3644187478 explain all four observed Kline-minus-aggTrades deltas across 03:59/04:00 UTC on 2026-12-22. The result is specific to one aggregate and does not establish a general timestamp-allocation rule.

## New research question

Are there other aggTrade groups on the same BTCUSDT UTC day whose first aggregate timestamp is within 100 ms before a minute boundary and whose exact raw constituent timestamps actually cross that boundary?

## Isolated discovery

- Stream the checksum-verified BTC22 aggTrades archive once and calculate exact per-minute totals.
- Select candidate aggregate rows whose first timestamp is no more than 100 ms before the next UTC minute boundary.
- Collect only each candidate's inclusive raw trade-ID range during one pass over the checksum-verified raw archive.
- Reject missing, duplicated, overlapping or inconsistent raw-ID ranges; do not infer a crossing from the aggregate timestamp alone.
- Ignore complete candidate groups whose raw timestamps do not cross the boundary.
- For every actual crossing, validate the exact raw group with the cycle-33 Decimal audit.
- Sum all verified crossing groups that share the same minute boundary, then compare the combined transfer with both adjacent 1m Kline rows. Do not compare each individual group against a residual that may represent several groups.
- Preserve matched, unexplained and rejected boundary outcomes independently. No forced pass and no universal rule claim.
- Inspect a JSON artifact containing all discovered crossing-group evidence and source archive hashes.

## Verification gate

Require Python 3.10–3.14, Windows path/regression tests, all three official SHA-256 sidecars and ZIP CRC checks, and an inspectable JSON artifact. The workflow downloads only BTC22 raw trades, aggTrades and 1m Klines for 2026-12-22.

Synthetic tests cover the 100 ms candidate boundary, a matched crossing group, two groups sharing one boundary, a complete non-crossing candidate, a missing raw constituent, an out-of-window aggregate and overlapping candidate ranges.

## Interpretation and safeguards

This cycle inventories only BTCUSDT USD-M Futures aggregates from 2026-12-22. It does not establish a universal Binance rule, validate any strategy, or make a profitability claim.

Historical/PAPER-only. No API credentials, authenticated endpoints, exchange accounts, orders, funds, live trading, paid services, new dependencies, secrets, or local Lenovo changes. Draft only; no merge to main.
