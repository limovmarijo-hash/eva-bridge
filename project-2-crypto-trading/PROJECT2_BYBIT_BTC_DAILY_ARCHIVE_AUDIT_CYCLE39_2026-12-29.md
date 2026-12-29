# Project 2 — cycle 39: Bybit BTCUSDT daily archive integrity and schema audit

Date: 2026-12-29  
Base: Cycle 38 confirmed all four public Bybit archive URLs for 2026-12-20 with HTTP 200.

## Isolated scope

Download only the BTCUSDT public linear-trades CSV.GZ and linear OB200 order-book ZIP for 2026-12-20 UTC. The combined advertised compressed size is approximately 271.1 MiB. No SOL archive is downloaded in this cycle; expand only after the BTC format and integrity gate passes.

## Audit performed

- Stream downloads in bounded chunks while calculating SHA-256 and checking Content-Length where supplied.
- Read the entire gzip stream to EOF so its built-in CRC/trailer validation executes.
- Read every non-directory ZIP member to EOF so ZIP CRC validation executes.
- Inspect trade CSV header, row count, positive finite price/size, taker side, symbol, timestamp ordering, and optional RPI field counts.
- Inspect newline-delimited order-book JSON structure, message types, symbol, timestamps, update IDs, cross-sequence values, bid/ask arrays, parse errors and reset snapshots.
- Keep raw archives in a temporary directory only; upload the compact JSON report, never the source data.
- No order placement, account access, credentials, API keys, or trading.

## Interpretation limits

This is an archive integrity and structural audit, not a fully reconstructed executable order book. Update-ID/sequence anomalies are reported, not silently repaired. A clean archive/schema result does not prove trade/book synchronization, executable fills, a strategy edge, or profitability. No historical RPI-adjusted conclusion is inferred from the presence or absence of an RPI column.

## Verification gate

Require Python 3.10–3.14, Windows unit tests, full gzip/ZIP stream validation, and an inspectable JSON artifact. If the archive layout differs from the documented assumptions, preserve the report as `REVIEW_REQUIRED` and do not proceed to feature calculation.

PAPER/historical only. No live trading, paid services, new dependencies, secrets, or local Lenovo changes. Draft only; no merge to `main`.
