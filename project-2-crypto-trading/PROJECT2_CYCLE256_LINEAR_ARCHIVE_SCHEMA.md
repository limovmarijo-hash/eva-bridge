# Project 2 — cycle 256: inspect real Linear archive message schema

## Purpose
Cycle 255 downloaded and CRC-validated all eight preregistered training ZIPs. This cycle inspects a small bounded sample of actual decompressed records to establish the message envelope before designing full replay validation.

## Scope
Downloads only the 2026-12-26 BTCUSDT and SOLUSDT Linear training archives. Reads at most eight non-empty JSON lines per symbol and reports structural metadata (field names, JSON types, event type, symbol, sequence/update-id types and bid/ask level counts). It deliberately omits price/size values and does not calculate market results.

## Safety and evidence boundary
No holdout date or 2026-12-31 quality-only data is accessed. No full archive is retained; files live in temporary storage. This is a sample inspection, not proof of whole-file schema consistency, timestamp monotonicity, sequence continuity, gaps/duplicates or usable book reconstruction. No live trading, credentials, paid data, new dependencies or local runtime changes.

## Verification
Unit tests run on Windows/Ubuntu and Python 3.10–3.14. A single Ubuntu Python 3.12 job downloads the two sample archives and inspects at most eight records each.

Draft/unmerged; stacked directly on Project 2 cycle 255 (#814). No merge to main.
