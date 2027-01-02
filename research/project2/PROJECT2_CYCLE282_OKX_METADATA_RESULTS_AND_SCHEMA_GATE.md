# Project 2 — cycle 282: record OKX metadata results and preserve the schema gate

## Result source

This cycle records the artifact produced by the exact-head Project 2 cycle 281 workflow for commit `213c6bd05b48a2f3a82ed42c6d2806b0de610224`. The artifact was independently retrieved and inspected. It is metadata only; no archive URL was followed and no archive content was read.

## Observed coverage

The public OKX historical metadata endpoint returned all 16 expected family/date/module cells for:

- Families: `BTC-USDT`, `SOL-USDT` (SWAP).
- Dates: 2026-12-26 through 2026-12-29 inclusive.
- Module 1: tick-by-tick trade archives, 8/8 cells present.
- Module 5: 5000-level order-book archives, 8/8 cells present.
- Missing cells: zero.
- Unparseable date records: zero.

Reported file sizes sum to:

| Module | Reported total |
| --- | ---: |
| 1 — trades | 89.78 MB |
| 5 — 5000-level order book | 576.59 MB |
| Combined | 666.37 MB |

These are metadata-reported sizes, not independently measured downloaded bytes. Module 5 files are named `.tar.gz`; module 1 files are named `.zip`.

## What this proves — and does not prove

The result confirms that OKX currently lists daily module-1 and module-5 files for both target families throughout the approved four-day training window. It does not prove that the archive contents are parseable, that the historical trade files retain RPI source provenance or sequence identity, or that module-5 records preserve RPI-aware total/non-RPI quantities and compatible sequence semantics.

The official historical endpoint documentation describes module identifiers, file metadata and availability caveats, but does not publish the historical archive column schemas. The live `books-rpi` and `trades` WebSocket schemas cannot be projected onto historical files without evidence.

## Decision

**Availability gate: PASS. Historical schema/RPI gate: OPEN. Research-source approval: NOT GRANTED.**

No archive files are downloaded or inspected in this cycle. The separate bounded-sample decision identified in cycle 281 remains a prerequisite; this cycle does not silently authorize it. No calculations, event joins, replay, markouts, backtests, or strategy changes are permitted from metadata availability alone.

## Preserved boundaries

- 2026-12-30 holdout remains locked and untouched.
- 2026-12-31 remains data-quality-only.
- Project 2 remains PAPER-only; no live orders or live capture.
- No credentials, paid services, new dependencies, or local runtime changes.
- No merge to `main`; this is a documentation-only continuation stacked on cycle 281 (#871).

## Verification provenance

- Exact-head cycle 281 workflow run: https://github.com/limovmarijo-hash/eva-bridge/actions/runs/53249781954
- Retrieved metadata artifact: `project2-okx-historical-metadata-cycle281`
- Artifact SHA-256 reported by GitHub: `07de97e2f49930576818ca7ec150082ca50a5f085d155e97adf22f663d69877c`
- Official OKX historical-data documentation: https://www.okx.com/docs-v5/en/
