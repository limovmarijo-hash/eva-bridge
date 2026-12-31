# Project 2 — cycle 146: preserve trade uncertainty across multiple reset epochs

This PAPER/research-only regression extends cycle 145 from one reset boundary to two independent update-ID resets in a single book stream.

The fixture places trades immediately before and after each reset snapshot. Trades before each authoritative snapshot replacement must remain unattributed; trades after each replacement may use only the newly established epoch. The test asserts two reset snapshots, two uncertain trades, two trades with a proven preceding book, valid same-epoch snapshot comparisons, and the fail-closed `REVIEW_REQUIRED` result.

No production replay/matching logic, strategy, thresholds, fills, fees, slippage, trading behavior, exchange accounts, orders, funds, credentials, secrets, paid services, new dependencies or local Lenovo/EVA runtime changed. No market-data or profitability claim. Draft/unmerged; stacked on Project 2 cycle 145, not `main`. Exact-head Python 3.10–3.14 and Windows CI required.
