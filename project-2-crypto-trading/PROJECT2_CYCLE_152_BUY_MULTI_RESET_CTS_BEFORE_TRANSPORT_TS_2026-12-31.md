# Project 2 — cycle 152: verify BUY reset epochs use cts before transport ts

PAPER/research-only regression complements cycle 151's multi-reset SELL coverage. Two replacement snapshots have exchange `cts` values earlier than their transport `ts`; BUY trades at each exact reset `cts` must use that epoch's replacement ask. Trades immediately before each reset remain separately uncertain. The expected report remains `REVIEW_REQUIRED`, not a clean market-data claim.

Test-only. No production replay/matching logic, strategy, thresholds, fills, fees, slippage, trading behavior, exchange accounts, orders, funds, credentials, secrets, paid services, new dependencies or local Lenovo/EVA runtime changed. No market-data or profitability claim. Draft/unmerged; stacked on Project 2 cycle 151, not `main`. Exact-head Python 3.10–3.14 and Windows CI required.
