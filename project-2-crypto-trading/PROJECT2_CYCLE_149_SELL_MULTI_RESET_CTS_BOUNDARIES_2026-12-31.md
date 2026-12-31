# Project 2 — cycle 149: SELL trades across multiple reset cts boundaries

PAPER/research-only test regression complementing cycle 148. It exercises two SELL trades immediately before independent Bybit update-ID reset snapshots and two SELL trades exactly at those snapshots' event times. The pre-reset trades remain unattributed; each exact-boundary trade must match the replacement epoch's bid with zero quote age. The complete replay must remain fail-closed as REVIEW_REQUIRED because the two pre-reset trades are uncertain.

Test-only. No production replay/matching logic, strategy, thresholds, fills, fees, slippage, trading behavior, exchange accounts, orders, funds, credentials, secrets, paid services, new dependencies or local Lenovo/EVA runtime changed. No market-data or profitability claim. Draft/unmerged; stacked on Project 2 cycle 148, not main. Exact-head Python 3.10–3.14 and Windows CI required.
