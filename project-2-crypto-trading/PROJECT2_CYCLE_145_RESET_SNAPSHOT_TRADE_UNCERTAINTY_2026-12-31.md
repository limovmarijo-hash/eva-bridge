# Project 2 — cycle 145: pin trade uncertainty across update-ID reset snapshots

This test-only cycle adds a reset-specific regression motivated by the completed seven-day audit. A trade strictly between the last event in one update-ID epoch and the reset snapshot is not attributable to either book and must be counted as uncertain. A trade after the reset snapshot must use the new epoch's book.

The fixture also proves that the later same-epoch snapshot can match while the overall audit correctly remains `REVIEW_REQUIRED` because one trade fell inside the reset boundary interval. This prevents a future change from treating a reset snapshot as if it retroactively supplied a book for trades before that snapshot.

No production replay, matching logic, strategy, thresholds, fills, fees, slippage, trading behavior, exchange accounts, orders, funds, credentials, secrets, paid services, new dependencies or local Lenovo/EVA runtime changed. PAPER/research test-only. Draft/unmerged; stacked on Project 2 cycle 144, not `main`. Exact-head Python 3.10–3.14 and Windows CI required.
