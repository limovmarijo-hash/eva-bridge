# Project 2 — cycle 255: full training-archive download and ZIP integrity

## Purpose
Cycle 254 proved that a GitHub-hosted runner can reach all eight preregistered Bybit Linear training objects and receive ZIP signatures. This cycle advances from prefix reachability to full byte-level validation.

## Scope
Downloads only BTCUSDT and SOLUSDT Linear archives for 2026-12-26 through 2026-12-29. Expected byte sizes are pinned to the successful cycle-254 Content-Range totals. Each archive is streamed into a temporary directory, SHA-256 hashed, checked for exact byte count, opened as ZIP, checked for duplicate member names, bounded by an 8 GB uncompressed-size limit, and fully CRC-tested with ZipFile.testzip(). Member names, sizes and CRC values are reported.

Archives are not extracted and are deleted when each temporary directory closes. No market rows, schema, timestamps, sequence continuity, gaps, duplicates in market messages or markouts are analyzed in this cycle. CRC validity is not proof of usable market data.

## Safety
The 2026-12-30 candidate holdout remains locked. 2026-12-31 remains data-quality-only and is not requested. No live trading, credentials, paid data, new dependencies, strategy tuning or local runtime changes. Historical/PAPER only.

## Verification
Unit tests run on Windows and Ubuntu, Python 3.10–3.14. A single Ubuntu Python 3.12 job performs the eight full downloads and CRC checks to avoid multiplying network use across the matrix. No archive artifact is uploaded or retained.

Draft/unmerged; stacked directly on Project 2 cycle 254 (#812). No merge to main.
