# Project 2 — cycle 59: populate reconstructed book event time metrics

## Independent finding
The cycle-58 exact-head historical audit successfully consumed 863,238 book events, but the emitted report still contained null values for `book.first_ts`, `book.first_cts`, `book.last_ts`, and `book.last_cts`. Those fields are already part of the report schema and are initialized by the matcher, but only the internal replay state was updated.

## Isolated correction
Populate the public book metrics from the first and each subsequent successfully parsed/applied event. Preserve event order and integer timestamp values. No matching, replay, strategy, or audit pass/fail semantics change.

## Regression
A deterministic three-event snapshot/delta/snapshot stream must report the first and last exchange timestamps and cts values, while retaining the existing successful audit status and full-stream consumption.

Historical/PAPER-only diagnostic correction. No live trading, credentials, paid data, secrets, new dependencies, or local Lenovo changes. Draft only; no merge to main.

## Verification gate
Run exact-head Python 3.10–3.14 and Windows matching tests, then repeat the historical BTCUSDT archive audit. Inspect the emitted artifact to ensure all four time fields are populated and archive CRC checks remain true.
