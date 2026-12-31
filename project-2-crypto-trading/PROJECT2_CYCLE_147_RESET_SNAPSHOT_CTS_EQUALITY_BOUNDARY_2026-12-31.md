# Project 2 — cycle 147: pin trade attribution at reset-snapshot cts equality

PAPER/research-only boundary regression extending cycle 146's multiple-reset coverage. A trade one millisecond before a reset snapshot remains unattributed because no proven preceding book exists in the replay window. A trade whose timestamp maps to exactly the reset snapshot's cts must see that snapshot as already applied and may use only the replacement book.

The test asserts one pre-snapshot uncertain trade, one trade with a proven preceding book at exact cts equality, a match against the replacement snapshot's opposite-side price, zero quote age for that exact-boundary trade, and the overall fail-closed `REVIEW_REQUIRED` status.

Test-only. No production replay/matching logic, strategy, thresholds, fills, fees, slippage, trading behavior, exchange accounts, orders, funds, credentials, secrets, paid services, new dependencies or local Lenovo/EVA runtime changed. No market-data or profitability claim. Draft/unmerged; stacked on Project 2 cycle 146, not `main`. Exact-head Python 3.10–3.14 and Windows CI required.
