# Project 2 — cycle 42: BTC trade price/side against preceding reconstructed book

Date: 2026-12-29  
Base: Cycle 41 validated the full-day BTCUSDT snapshot/delta replay against the next full snapshot with exact top-200 bid/ask agreement.

## Objective

Use the verified `cts` event-time clock to compare each archived trade with the immediately preceding reconstructed visible L2 book. For Buy trades inspect asks; for Sell trades inspect bids.

## Descriptive metrics

- Count trades whose exact price is present anywhere in the opposite-side book.
- Separately count trades at the best opposite price.
- Separately count trades at or beyond the best opposite price (Buy >= best ask; Sell <= best bid).
- Split all measures by aggressor side.
- Count trades before the first archived book message; do not fabricate a preceding state.
- Preserve the raw archive RPI values without assigning numeric meaning.
- Re-run the snapshot/delta replay and final-snapshot comparison in the same streaming pass.

## Interpretation limits

Price presence is not a fill. It does not account for queue position, displayed quantity consumed before the trade, hidden/RPI liquidity, exchange matching priority, network latency or intra-message event ordering. A price absent from the last published book is a diagnostic case, not proof of bad data or an impossible execution. The metrics must not be used as a profitability or live-trading signal.

## Verification

Require Python 3.10–3.14, Windows synthetic tests, full GZIP/ZIP stream validation, zero event-order/schema/book-integrity regressions, and exact final-snapshot reconciliation. Preserve descriptive price-match rates regardless of their magnitude.

Historical/PAPER-only. No API credentials, accounts, live orders, paid services, new dependencies, secrets, or local Lenovo changes. Draft only; no merge to `main`.


### Denominator and event ordering

Per-side percentages use only trades for which a preceding book state exists; the trades before the first archived snapshot are reported separately and excluded from those percentages. The stream is merged in archive order using `cts <= trade timestamp` before each trade. The final book stream is consumed to EOF so the end-of-day snapshot comparison and ZIP CRC check still execute.
