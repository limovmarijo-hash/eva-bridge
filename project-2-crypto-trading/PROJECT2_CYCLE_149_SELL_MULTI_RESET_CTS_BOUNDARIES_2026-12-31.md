# Project 2 — cycle 149: SELL trades at multiple reset cts boundaries

PAPER/research-only test regression complementing cycle 148. It exercises SELL trades exactly at two independent Bybit update-ID reset snapshot event times. Each trade must be matched against the replacement epoch's bid, with zero quote age, while the full replay remains fail-closed as REVIEW_REQUIRED.

Test-only. No production replay/matching logic, strategy, thresholds, fills, fees, slippage, trading behavior, exchange accounts, orders, funds, credentials, secrets, paid services, new dependencies or local Lenovo/EVA runtime changed. No market-data or profitability claim. Draft/unmerged; stacked on Project 2 cycle 148, not main. Exact-head Python 3.10–3.14 and Windows CI required.
