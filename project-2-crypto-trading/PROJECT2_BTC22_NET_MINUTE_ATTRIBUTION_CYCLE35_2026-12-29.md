# Project 2 — cycle 35: net BTC22 boundary transfers per minute

Date: 2026-12-29  
Builds on PR #288 / cycle 34, head `10a791a76cbed88da1c8ce5f149d29878735ffe8`.

## New finding from cycle 34 evidence

The checksum-verified BTCUSDT 2026-12-22 archive scan found 165 verified crossing groups at 165 distinct minute boundaries. The boundary-local comparison matched 111 boundaries and marked 54 as unexplained.

A second, independent Decimal analysis summed the transfers from every verified boundary into each affected minute. A minute can receive volume from a group crossing its opening boundary and lose volume to a group crossing its closing boundary. Comparing either boundary in isolation therefore omits the adjacent boundary's contribution to the shared minute.

The cycle-34 artifact was re-read from its ZIP. Across 300 distinct affected minutes, the combined incoming/outgoing transfer matched the observed Kline-minus-aggTrades deltas for all four metrics in every minute: 300/300 minute rows matched. All 54 boundary-local residuals were explained by the combined per-minute model. This does not change the underlying raw group evidence and does not establish a universal Binance rule.

## Isolated implementation

- Preserve each boundary-local report and its 111/54 diagnostic counts.
- Sum all verified boundary transfers into a net prediction for each affected minute.
- Require repeated observed values for a shared minute to agree exactly.
- Determine the top-level result from the combined per-minute comparison, not from isolated boundary verdicts.
- Publish explicit affected, matched and unexplained minute counts plus the full minute-level Decimal evidence.
- Keep rejected raw groups as a review-required result; never suppress or reinterpret them as matches.

## Regression coverage

- Two crossing groups at consecutive minute boundaries, both locally unexplained but jointly matching all three affected minutes.
- A one-unit-in-the-last-decimal synthetic residual remains review-required.
- Existing single-boundary, multiple-groups-at-one-boundary, non-crossing, missing-ID and overlap tests remain required.

## Verification gate

Require Python 3.10–3.14, Windows path/regression tests, the real BTC22 archive scan with all three official SHA-256 sidecars and ZIP CRC checks, and an inspectable JSON artifact. The real scan must report minute-level counts separately from boundary-local diagnostics.

## Safeguards

Historical/PAPER-only. No strategy changes, exchange credentials, accounts, orders, funds, live trading, paid services, new dependencies, secrets, or local Lenovo changes. Draft only; no merge to main.
