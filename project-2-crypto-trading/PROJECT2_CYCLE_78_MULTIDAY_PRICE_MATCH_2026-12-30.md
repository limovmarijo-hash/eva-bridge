# Project 2 — cycle 78: three-day trade/book price-presence audit

## Objective

Extend the previously verified single-day cycle 42 price/side diagnostic to the three UTC days whose trade/order-book archive integrity and TS/CTS chronology were independently validated in cycle 77.

## Method

- Reuse the existing `match_trade_book_streams` implementation without changing its matching semantics.
- For each UTC day, compare each trade with the immediately preceding reconstructed visible L2 book using `cts <= trade timestamp`.
- Buy trades inspect asks; Sell trades inspect bids.
- Report exact opposite-side price presence, exact best opposite price, and at-or-beyond-best measures separately by side.
- Keep trades before the first archived book message separate from the matched denominator.
- Require full GZIP/ZIP EOF/CRC consumption, valid schema and replay state, exact final-snapshot reconciliation, and bounded UTC day ranges.
- Aggregate raw counts first and calculate weighted percentages over trades with a preceding book state; never average daily percentages.

## Interpretation and safety

These are descriptive price-presence diagnostics, not fills. They do not model queue position, quantity consumed, hidden/RPI liquidity, exchange matching priority, latency, or profitability. Raw RPI values remain uninterpreted.

Historical/PAPER only. No credentials, accounts, live orders, paid services, new dependencies, secrets, or local Lenovo changes. Downloaded archives are temporary and deleted after the run. Draft/unmerged.
