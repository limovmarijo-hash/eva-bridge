# Project 2 — cycle 267: UTF-8 failure during iterator construction

## Finding

Cycles 264–266 normalize UnicodeDecodeError raised by the text iterator's `next()` operation, including before the first yielded record. The adjacent boundary is `iter(stream)` itself raising UnicodeDecodeError before iteration begins. Previously this escaped as a raw exception rather than the stable replay error contract.

## Change and regression

The JSONL line iterator now catches UnicodeDecodeError during iterator construction and reports `invalid_utf8_at_line:1`. A deterministic iterable whose `__iter__` raises verifies the exact fail-closed error.

## Scope

A narrow error-normalization fix plus regression. No Decimal book behavior, archive selection, holdout data, acquisition or training inputs changed. Historical/PAPER only. No holdout access, trading, credentials, paid data, new dependencies or local runtime changes. The 2026-12-30 holdout remains locked and 2026-12-31 remains data-quality-only.

## Verification

Dedicated exact-head CI compiles Project 2 and runs the complete regression suite on Windows and Ubuntu with Python 3.10–3.14. All ten jobs must pass on the final head. Draft/unmerged; stacked directly on Project 2 cycle 266 (#835). No merge to main.
