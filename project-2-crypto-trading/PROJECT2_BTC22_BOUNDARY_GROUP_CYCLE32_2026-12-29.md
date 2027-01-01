# Project 2 — cycle 32: reconstruct the BTC22 aggTrade at the 03:59/04:00 UTC boundary

Date: 2026-12-29
Scope: one historical BTCUSDT USD-M Futures aggregate; PAPER-only.

## Starting evidence

The 2026-12-20/21 raw constituent analysis verified two examples of 100 ms aggTrade grouping across minute boundaries. A third candidate remains unverified:

- Date: 2026-12-22 UTC
- aggTrade ID: 3644187478
- Aggregate timestamp: 03:59:59.964 UTC
- Price: 45,828.6
- Quantity: 6.056 BTC
- Buyer-maker: true
- Underlying raw trade ID range: 8564282492–8564282554 (63 IDs)
- Adjacent-minute BTC Kline/aggTrades residual: 5.917 BTC

The raw archive candidate for BTC22 previously passed the official SHA-256 sidecar, ZIP CRC, schema, UTC-day membership, and strictly increasing trade-ID checks. This cycle uses only the BTC22 raw and aggTrades archives; it does not download BTC20/21 again.

## Isolated audit

- Add a focused archive-backed audit for the single aggregate ID and expected inclusive raw-ID range.
- Verify both official SHA-256 sidecars and ZIP CRC before parsing, using the existing strict raw/aggTrade archive readers.
- Reconstruct all 63 raw constituents and require contiguous IDs, exact price and buyer-maker side, exact quantity and quote totals, a group span no greater than 100 ms, and a cross of the 04:00:00 UTC minute boundary.
- Check whether the aggTrade timestamp equals the first raw constituent timestamp.
- Add synthetic regressions for missing IDs, quantity/quote mismatch, price/side mismatch, no boundary crossing, over-100-ms span, and timestamp mismatch.
- Do not adjust data, infer missing trade types, or change strategy logic.

## Verification gate

Require exact-head Python 3.10–3.14 and Windows path/regression CI. Require the focused BTC22 archive job to pass both sidecar checks and publish its JSON artifact. Inspect the 63-constituent report before drawing any conclusion.

Historical/PAPER-only. No API credentials, authenticated endpoints, exchange accounts, orders, funds, live trading, paid services, new dependencies, secrets, or local Lenovo changes. Draft only; no merge to main.
