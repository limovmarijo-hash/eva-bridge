# Project 2 — cycle 150: verify SELL matching uses cts over future transport ts

PAPER/research-only test regression complementary to the existing BUY clock-alignment case and cycle 149 SELL reset-boundary coverage. A SELL trade is evaluated after the book delta and matching replacement snapshot are effective by exchange event cts, while their transport ts values are still later. The trade must match the updated bid with a 50 ms quote age; the audit remains descriptive and fail-closed.

Test-only. No production replay/matching logic, strategy, thresholds, fills, fees, slippage, trading behavior, exchange accounts, orders, funds, credentials, secrets, paid services, new dependencies or local Lenovo/EVA runtime changed. No market-data or profitability claim. Draft/unmerged; stacked on Project 2 cycle 149, not main. Exact-head Python 3.10–3.14 and Windows CI required.
