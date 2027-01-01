# Project 2 — cycle 62: isolate foreign trade symbols from BTC observations

## Finding

The book replay now rejects foreign or unidentified book events before applying them. A parallel review found that foreign trade rows were counted as symbol mismatches but still flowed into BTC side and book-price observations. The audit correctly ended in REVIEW_REQUIRED, yet its intermediate BTC metrics could be contaminated.

## Isolated correction

Keep the foreign row visible in row_count and symbol_mismatches, then skip it before BTC timestamp, side, and preceding-book observations. Add a deterministic ETHUSDT-then-BTCUSDT regression where the ETH price would otherwise match the BTC opposite book. Verify only the BTC row contributes to all trade-side counters and the audit remains REVIEW_REQUIRED.

## Scope

Historical/PAPER-only diagnostic. No strategy changes, live trading, credentials, paid data, secrets, new dependencies, or local Lenovo changes. Draft/unmerged; no merge to main.

## Verification gate

Run exact-head tests on Windows and Python 3.10–3.14. Confirm the new regression fails before the guard and passes after it. This remains descriptive price/side presence, not a fill, queue, latency, or profitability simulation.
