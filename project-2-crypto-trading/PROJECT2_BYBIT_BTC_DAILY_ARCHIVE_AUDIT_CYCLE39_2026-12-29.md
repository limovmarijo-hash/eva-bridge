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


## Exact-head results — 2026-12-29

- Verified code head: `fbc8f764cc0258b315fc3c8f37cdfb0b9a27ce51`.
- Workflow run `52605655742`: all seven jobs passed — Python 3.10–3.14, Windows, and full archive audit.
- Overall status: `ARCHIVE_STREAM_AUDIT_OK`.
- Artifact `18180796152`, SHA-256 `b363ff369dac5453d13ad52f313337217e7c8ffd5c7a3d0a5cb0cd97b528b705`.

### BTCUSDT trades — 2026-12-20 UTC

- Downloaded 91,360,388 bytes; SHA-256 `30759a7eaf41fc86435a4c9634a0c9bf552b52bd2147629042e90b6be0b611ab`.
- GZIP stream read to EOF; CRC/trailer validation passed.
- 2,633,511 rows; 0 invalid rows; 0 symbol mismatches; 0 timestamp regressions.
- Taker-side counts: Buy 1,303,662; Sell 1,329,849.
- First trade timestamp `1797724800.0922`; last `1797811199.9767`.
- `RPI` column is present; every raw value was `0` (2,633,511 rows). This report records the literal field values only; it does not infer the archive's numeric flag semantics.

### BTCUSDT order book — 2026-12-20 UTC

- Downloaded 192,769,342 bytes; SHA-256 `e1c6b9949e019babb86a6a5e1403566a4b79950d35bf88fb9e52f0657bd42204`.
- One ZIP member, `2026-12-20_BTCUSDT_ob200.data`; member read to EOF and ZIP CRC validation passed.
- 863,238 valid JSON messages: 2 snapshots and 863,236 deltas.
- Top-level keys: `cts,data,topic,ts,type`; data keys: `a,b,s,seq,u`.
- 0 parse errors, missing fields, symbol mismatches, timestamp regressions, update-ID regressions, sequence regressions or reset snapshots.
- Observed maximum per message: 400 bid levels and 400 ask levels. This is recorded as observed; no depth interpretation is inferred from the `ob200` filename.
- Top-level `ts` range: `1797724801283` to `1797811201283` milliseconds.

The raw archives were held only in the hosted runner's temporary directory and removed after the audit; `retained_archive_bytes=0`.

## Next gate

Before H1 features or any strategy conclusions, inspect the official meaning of the archive `RPI` flag and the OB200/observed-level relationship, then compare trade timestamps with both order-book `ts` and `cts`. Do not infer event-time synchronization from file availability or monotonicity alone.
