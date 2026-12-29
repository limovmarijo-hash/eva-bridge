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

## Verification

- Synthetic tests cover exact adjacent-minute attribution, missing IDs, quantity/quote mismatch, missing boundary crossing, >100 ms spans, aggregate timestamp mismatch, unexplained residuals and buyer-aggressor taker-buy handling.
- Exact-head CI must pass Python 3.10–3.14 and Windows path/regression tests.
- The focused real-archive job must verify all three official SHA-256 sidecars and ZIP CRCs, publish a JSON artifact, and independently inspect the artifact.

## Interpretation limits and safeguards

A matching result explains only this one selected BTCUSDT aggregate and its two adjacent minutes. It does not establish a general timestamp-allocation rule for all aggregates, dates, symbols or market conditions, and it does not validate any strategy or profitability claim.

Historical/PAPER-only. No API credentials, authenticated endpoints, exchange accounts, orders, funds, live trading, paid services, new dependencies, secrets, or local Lenovo changes. Draft only; no merge to \`main\`.
