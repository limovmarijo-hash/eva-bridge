# Project 2 — BTCUSDT 2026-12-22 raw-trades candidate verification

Date: 2026-12-28 (Europe/Zagreb)
Branch: `research/project2-btc22-raw-archive-preflight-2026-12-28`
Scope: isolated candidate download and validation; no replacement of the pre-existing invalid ZIP.

## Evidence

Bridge task: `20261228050900000000000000000000`
- Operation: `powershell_exec`
- Envelope status: `success`
- PowerShell exit code: `0`
- Completed: `2026-12-28T05:14:38.407826Z`
- Script SHA-256: `0784376c7a3dcaaf0cd7c6b9a83a46d3f94f1880b077d536f197832dc2da2286`

The task downloaded the official Binance USD-M Futures daily raw-trades archive for BTCUSDT, 2026-12-22, and the matching official `.CHECKSUM` sidecar into separate `.download` candidate paths. It then:
1. Matched the downloaded ZIP SHA-256 to the official sidecar.
2. Read the ZIP member and completed a CRC test.
3. Checked the expected six-column trade CSV header/schema.
4. Parsed each row's trade ID, price, quantity, quote quantity, timestamp, and buyer-maker flag.
5. Rejected invalid/non-finite or non-positive numeric values and invalid maker flags.
6. Required every timestamp to resolve to 2026-12-22 UTC and trade IDs to increase strictly.
7. Moved the passing files to candidate names only after validation.

Reported candidate:
- Member: `BTCUSDT-trades-2026-12-22.csv`
- Rows: `7,618,201`
- First trade ID: `8563388436`
- Last trade ID: `8571007437`
- First timestamp: `2026-12-22T00:00:00.001000+00:00`
- Last timestamp: `2026-12-22T23:59:59.943000+00:00`
- ZIP CRC: `PASS`
- Candidate size: `57,013,013` bytes
- SHA-256 / official checksum: `0ef20f6e8f806750808a7805895025dc3d8f6b08b6da6aeb70a5eb02e5c9f2b3`

## Correct interpretation

This is a checksum- and CRC-validated candidate with a valid six-column schema, positive finite numeric fields, UTC-day membership, and strictly increasing trade IDs.

It does **not** yet prove:
- every expected trade ID is present (the check requires strict increase, not contiguity);
- timestamps are strictly monotonic independently of trade IDs;
- exact completeness against an independent source or daily aggregate totals;
- correctness of any strategy or profitability.

Do not label the full multi-day raw-trades dataset VERIFIED on the strength of this one file. Preserve the earlier invalid ZIP as evidence; it was not overwritten or deleted.

## Next bounded research gate

1. Reconcile this candidate's aggregate trade quantities and quote quantities against the official BTCUSDT daily Kline totals for 2026-12-22, using the exact UTC-day boundary.
2. Inspect timestamp monotonicity and duplicate IDs explicitly; record any gaps without assuming that trade IDs must be contiguous.
3. Only after reconciliation, use the candidate to investigate the previously identified aggregate group near 2026-12-22 03:59:59.964 UTC and the 03:59/04:00 minute boundary.
4. Keep all work PAPER/research-only. Do not change strategy logic or initiate live trading.

**Status:** BTC22 raw-trades candidate integrity and schema checks PASSED. Independent content reconciliation and strategy use remain pending.
