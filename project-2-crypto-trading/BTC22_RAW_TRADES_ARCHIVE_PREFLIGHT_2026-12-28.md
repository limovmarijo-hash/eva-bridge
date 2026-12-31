# Project 2 — BTCUSDT 2026-12-22 raw-trades archive preflight

Date: 2026-12-28  
Branch: `research/project2-btc22-raw-archive-preflight-2026-12-28`  
Scope: read-only local staging inspection; no archive was downloaded, repaired, deleted, or overwritten.

## Evidence

1. Bridge task `20261228050500000000000000000000` inspected the aggTrades-named path. That exact file and its checksum sidecar were absent. The directory scan did find a different file: `BTCUSDT-trades-2026-12-22.zip`, size 13,340,644 bytes. This established that the raw-trades archive name, not the aggTrades archive name, is the relevant next target.
2. A first follow-up task, `20261228050700000000000000000000`, was rejected with `invalid_script_payload` before PowerShell execution. It provides no file evidence and must not be counted as a test.
3. Corrected read-only task `20261228050800000000000000000000` ran against `%LOCALAPPDATA%\EVA\Project2-Data-Staging\2026-12-20_to_2026-12-23\trades_raw\BTCUSDT\BTCUSDT-trades-2026-12-22.zip`. The file exists, but .NET ZIP opening failed with `End of Central Directory record could not be found`. The command returned exit code 1. The Bridge envelope's outer `status: success` only means the request was processed; the PowerShell operation itself failed.

## Decision

The existing BTC22 raw-trades ZIP is incomplete or structurally invalid and must not be used for analysis. No SHA-256/checksum match or ZIP CRC pass was established for it. The checksum sidecar status was not emitted because ZIP opening failed before the script printed its report; do not infer that it is absent.

The file was only inspected. It was not changed. Preserve it as evidence; do not overwrite or delete it.

## Next bounded step

- Retrieve only the official BTCUSDT USD-M Futures daily raw-trades archive for 2026-12-22 and its matching `.CHECKSUM` from Binance Public Data.
- Download into a separate candidate filename, leaving the current invalid ZIP untouched.
- Verify the candidate's SHA-256 against the official sidecar, read the ZIP member fully to EOF/CRC, verify exact CSV schema and chronological coverage, and record row count plus first/last IDs/timestamps.
- Only if all checks pass, use the candidate to inspect the previously identified 6.056 BTC aggregate group near 2026-12-22 03:59:59.964 UTC and the 03:59/04:00 minute boundary.
- Do not re-download the already verified BTC20/BTC21 raw-trades archives. Do not change any strategy, source archive, or trading behavior.

## Safety and evidence limits

Project 2 remains PAPER-only. This preflight is not a market result and establishes no trading edge. The current invalid file remains unmodified; no corrected archive has yet been obtained.
