# Project 2 — cycle 142: future cts must not be applied early

PAPER/research test-only regression extending cycle 141.

A Bybit order-book delta has transport `ts=1000` but exchange event-time `cts=1100`. A BTCUSDT trade at 1050 must use the preceding snapshot at `cts=1000` and must not apply the delta merely because its transport timestamp is earlier than the trade.

The fixture makes the delta add ask price 102. The trade at 102 must therefore not be counted in the preceding opposite book; quote age remains 50 ms and the price is absent from the trade-time book. The aggregate delta-update counter later records both price updates when the stream tail is consumed, so it is not a trade-boundary metric. The fixture deliberately leaves the future delta and later replacement snapshot unapplied at the 1050 trade boundary. When the remaining stream is consumed, the delta's update ID skips one value; that independent integrity gap keeps the overall result `REVIEW_REQUIRED`. This test does not claim a complete market result.

No production replay, matching logic, strategy, thresholds, fills, fees, slippage, trading behavior, exchange accounts, orders, funds, credentials, secrets, paid services, new dependencies or local Lenovo/EVA runtime changed. No market data or profitability claim. Draft/unmerged; stacked on Project 2 cycle 141, not `main`. Exact-head Python 3.10–3.14 and Windows CI required.
