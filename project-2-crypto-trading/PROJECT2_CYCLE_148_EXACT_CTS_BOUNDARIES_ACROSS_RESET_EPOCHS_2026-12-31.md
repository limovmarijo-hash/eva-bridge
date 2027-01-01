# Project 2 — cycle 148: exact cts boundaries across multiple reset epochs

PAPER/research-only test regression extending cycle 147. Two independent update-ID reset snapshots are exercised in one replay. A trade immediately before each reset remains unattributed; a trade at exactly each reset snapshot's `cts` must use that epoch's replacement book, not the preceding epoch's book.

The test asserts two reset snapshots, two uncertain pre-reset trades, two proven exact-boundary trades, opposite-book price matches for both replacement snapshots, zero quote age for both exact-boundary trades, and the overall fail-closed `REVIEW_REQUIRED` result.

Test-only. No production replay/matching logic, strategy, thresholds, fills, fees, slippage, trading behavior, exchange accounts, orders, funds, credentials, secrets, paid services, new dependencies or local Lenovo/EVA runtime changed. No market-data or profitability claim. Draft/unmerged; stacked on Project 2 cycle 147, not `main`. Exact-head Python 3.10–3.14 and Windows CI required.
