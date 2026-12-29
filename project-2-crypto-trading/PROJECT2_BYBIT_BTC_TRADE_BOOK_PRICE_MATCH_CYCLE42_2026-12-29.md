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


## First hosted data-audit result — 2026-12-29

The archive-audit job in workflow run `52608020069` completed successfully and produced artifact `18179954206`, SHA-256 `cdcc8283d7d0a7f2378f4d6315da12bde4821cb1bcade5905da722b9cc5a1b37`. Its status was `TRADE_BOOK_MATCH_AUDIT_OK`; both GZIP and ZIP CRC checks passed, and the final full snapshot still matched exactly.

- Trades: 2,633,511 rows; 0 invalid rows, symbol mismatches or timestamp regressions.
- Trades with a preceding book: 2,633,433; 78 occurred before the first archived book message.
- Buy trades in the matched subset: 1,303,658.
  - Price present on opposite ask side: 1,144,007 (87.7536%).
  - Price exactly at best ask: 352,519 (27.0408%).
  - Price at or above best ask: 1,227,830 (94.1834%).
- Sell trades in the matched subset: 1,329,775.
  - Price present on opposite bid side: 1,173,405 (88.2409%).
  - Price exactly at best bid: 383,160 (28.8139%).
  - Price at or below best bid: 1,264,524 (95.0931%).
- No trade encountered an empty opposite-side book.
- Raw `RPI` value counts: `0` for all 2,633,511 rows; semantics remain unassigned.

These are event-time price-presence diagnostics, not fill rates. The gap between exact price presence and at/beyond-best measures may reflect swept levels, 100 ms book publication, RPI/hidden liquidity, or other event ordering; this report does not distinguish those causes.

### Verification status distinction

The data-audit job above completed successfully on the initial attempt. That attempt exposed a test-harness bug: list-backed synthetic book lines restarted at the beginning on each read. The production archive stream is a forward-only text stream, so the data job itself completed, but the unit-test jobs did not finish. The implementation now converts the supplied book source to a single iterator and the test jobs have a 10-minute limit. Corrected exact-head Python/Windows test verification is still pending; no claim that all CI jobs passed is made.
