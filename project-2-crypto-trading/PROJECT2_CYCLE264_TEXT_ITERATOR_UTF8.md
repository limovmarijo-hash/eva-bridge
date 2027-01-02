# Project 2 — cycle 264: cover UTF-8 errors raised by text iterators

## Finding

Cycle 262 normalizes UTF-8 errors raised while iterating a decoded text stream, while cycle 263 pins byte-stream decoding and physical line counting across blank CRLF records. The exception raised directly by the iterator's `next()` operation is a separate control-flow branch and needs an explicit regression.

## Regression

A deterministic text iterator yields one valid snapshot line and then raises `UnicodeDecodeError` on its next call. Replay must reject the stream as `invalid_utf8_at_line:2`.

## Scope

Test-only. Production replay logic, Decimal book behavior, archive selection, report scope, acquisition and data are unchanged. Historical/PAPER only. No holdout access, trading, credentials, paid data, new dependencies or local runtime changes. The 2026-12-30 holdout remains locked and 2026-12-31 remains data-quality-only.

## Verification

Dedicated exact-head CI compiles Project 2 and runs the complete regression suite on Windows and Ubuntu with Python 3.10–3.14. All ten jobs must pass on the final head. Draft/unmerged; stacked directly on Project 2 cycle 263 (#825). No merge to main.
