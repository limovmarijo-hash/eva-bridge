# Project 2 — cycle 151: verify SELL reset epochs use cts before transport ts

PAPER/research-only regression combines the established multi-reset SELL boundary case with cycle 150's exchange-event-clock precedence. Two replacement snapshots have exchange `cts` values earlier than their transport `ts`; SELL trades at each exact reset `cts` must use that epoch's replacement bid. Trades immediately before each reset remain separately uncertain. The expected report remains `REVIEW_REQUIRED`, not a clean market-data claim.

Test-only. No production replay/matching logic, strategy, thresholds, fills, fees, slippage, trading behavior, exchange accounts, orders, funds, credentials, secrets, paid services, new dependencies or local Lenovo/EVA runtime changed. No market-data or profitability claim. Draft/unmerged; stacked on Project 2 cycle 150, not `main`. Exact-head Python 3.10–3.14 and Windows CI required.
