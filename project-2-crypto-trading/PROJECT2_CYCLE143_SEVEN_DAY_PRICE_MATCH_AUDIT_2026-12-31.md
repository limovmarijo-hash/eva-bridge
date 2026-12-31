# Project 2 — cycle 143: run seven-day trade/book price-match audit

Research-only workflow enablement for the existing seven-day BTCUSDT trade/book price-match audit.

The cycle-142 regression now passes the Python 3.10–3.14 and Windows test matrix, and the 2026-12-20 daily price-match audit completed with `TRADE_BOOK_MATCH_AUDIT_OK`. The next useful evidence step is to run the existing seven-day price-match pipeline over 2026-12-14 through 2026-12-20, including the previously questioned 2026-12-17 session.

This change opts Spiral-independent Project 2 cycle 143 into the existing multi-day price-match unit tests, Windows tests, and audit job. It deliberately skips repeating the already-running seven-day archive-clock audit on this branch. No replay or matching logic, strategy, thresholds, fees, slippage, trading behavior, exchange accounts, orders, funds, credentials, secrets, paid services, new dependencies or local Lenovo/EVA runtime changed.

PAPER/research only. Draft/unmerged; stacked on Project 2 cycle 142, not `main`. The resulting artifact must be inspected before any market-data conclusion is made.
