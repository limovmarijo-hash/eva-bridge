# Project 2 — cycle 73: reject duplicate order-book price levels

## Independent finding

The snapshot/delta replay parser now rejects duplicate decoded JSON object keys and non-standard JSON constants, but the side parser still silently overwrites repeated price levels when converting each side's array into a dictionary. A repeated price can therefore make one event ambiguous; zero-size rows also need to count as seen so a later duplicate cannot evade the check.

## Isolated correction

- Track every parsed price in a per-side seen-price set.
- Reject a repeated Decimal price before adding or applying any book state, including duplicates where one row has size zero.
- Keep bid and ask validation atomic: both sides are parsed before clocks, sequence values, or book state are changed.
- Add bid-side and ask-side regressions interleaved between valid snapshot/delta/snapshot messages. Confirm the malformed events are counted and skipped, clocks and sequence observations remain unchanged, and the final snapshot still reconciles exactly.

## Scope and safeguards

Historical/PAPER-only data-integrity correction. No strategy changes, live trading, credentials, paid data, secrets, new dependencies, or local Lenovo changes. Invalid input remains visible and fail-closed. Draft/unmerged; stacked on Project 2 cycle 72, not main. Exact-head Python 3.10–3.14 and Windows CI required; no success claimed until complete.
