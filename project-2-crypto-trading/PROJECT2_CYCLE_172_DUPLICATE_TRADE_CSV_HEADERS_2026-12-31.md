# Project 2 — cycle 172: reject duplicate trade archive CSV headers

## Finding

The Bybit trade archive scanner used `csv.DictReader` and checked that required header names existed. Python's dictionary construction silently overwrites earlier values when a CSV header contains the same name more than once. A duplicate required column such as `price` could therefore make the selected field ambiguous while passing the required-column subset check.

## Change

Reject duplicate CSV header names before reading any trade rows, while preserving the existing required-column validation and scan semantics. Add a synthetic gzip CSV regression with a duplicate `price` header.

## Validation

The exact-head workflow runs the bounded scanner suite on Python 3.10–3.14 and Windows, then repeats the two established public archive scans (2026-12-15 and 2026-12-17) on this exact head. Archive scans remain bounded and read-only; outputs are temporary workflow artifacts.

## Scope and limits

PAPER/research-only. No strategy, replay matching, fees, slippage, order simulation, live trading, credentials, paid services, new dependencies or local runtime changes. The two historical windows remain selected outliers, not a representative sample or evidence of predictive edge.

Draft/unmerged; stacked directly on Project 2 cycle 171, not `main`. No merge to `main`.
