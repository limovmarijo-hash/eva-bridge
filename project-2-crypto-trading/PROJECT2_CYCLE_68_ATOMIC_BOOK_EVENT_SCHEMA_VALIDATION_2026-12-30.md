# Project 2 — cycle 68: validate complete book-event schema before BTC metrics

## Independent finding

The daily archive audit still converted JSON event fields with `int()`. That accepts booleans, floats (truncating them), and numeric strings. It also updated TS and CTS clocks independently, so a partially malformed event could contribute one clock while failing another, making the two event timelines non-corresponding. Invalid bid/ask containers could similarly be reported only after timestamp and sequence metrics had already been updated.

## Isolated correction

Require actual JSON integers for `ts`, `cts`, `u`, and `seq` (explicitly excluding booleans). Validate both bid and ask containers before changing any BTC-specific state. If any required field is invalid, increment the existing missing-field counter once and skip the entire event. Only fully valid events may update timestamps, clock arrays, sequence state, or depth observations.

## Regression

Exercise boolean, float, and numeric-string integer fields plus invalid bid/ask container shapes. Interleave each malformed event between valid BTCUSDT snapshot/delta/snapshot messages. Assert that no partial TS/CTS values, sequence state, or depth observations leak from the malformed event.

## Scope and safeguards

Historical/PAPER-only schema and data-quality correction. No strategy changes, live trading, credentials, paid data, secrets, new dependencies, or local Lenovo changes. Invalid input remains visible and keeps the archive audit fail-closed.

Draft/unmerged; stacked on Project 2 cycle 67, not main.
