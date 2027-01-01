# Project 2 — cycle 254: bounded Linear archive reachability probe

## Purpose
Cycle 253 confirmed the official directory listings but this execution environment could not resolve the archive host. This cycle tests whether GitHub-hosted Actions can retrieve a small prefix from the exact preregistered training archive URLs.

## Scope
- Eight URLs: BTCUSDT and SOLUSDT Linear, 2026-12-26 through 2026-12-29 only.
- Each request asks for bytes 0–65535 and reads at most 64 KiB before closing.
- The probe records HTTP status, bytes read, response headers and the ZIP signature.
- No archive is saved, no full download is attempted, no checksum/CRC/schema/sequence validation is claimed, and no market calculations are performed.

## Safety
The 2026-12-30 candidate holdout remains locked. 2026-12-31 remains data-quality-only and is not requested. No credentials, paid data, new dependencies, live trading, strategy tuning or local runtime changes.

## Interpretation
A passing prefix probe establishes only that the official host returned a ZIP-looking prefix for all eight exact URLs. It does not establish archive integrity or usable order-book data. A failed probe records a network/source access blocker, not archive absence or corruption.

## Verification
Unit tests run on Windows and Python 3.10–3.14. A separate Ubuntu job executes the bounded network probe. The cycle remains unverified until the exact-head workflow completes; the source probe outcome is reported separately from unit-test success.

Draft/unmerged; stacked directly on Project 2 cycle 253 (#811). No merge to main.
