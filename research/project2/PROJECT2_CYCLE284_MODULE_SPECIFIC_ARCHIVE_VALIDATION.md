# Project 2 — cycle 284: validate module-specific archive identity

## Finding

Cycle 283 corrected .tar.gz date extraction for OKX module 5. A follow-up audit found that the shared filename expression still accepted either .zip or .tar.gz for both modules. In addition, a metadata detail without an explicit instType was treated as SWAP by a permissive default. Either condition could allow contradictory or incomplete metadata to count toward the availability matrix.

## Narrow correction

- Module 1 accepts date-bearing .zip filenames only.
- Module 5 accepts date-bearing .tar.gz filenames only.
- A known archive suffix that contradicts the requested module fails closed, even if an optional timestamp field is present.
- Metadata details count only when instType is explicitly SWAP; missing type is not inferred.
- Existing ISO date validation, timezone handling, explicit missing-cell reporting, and timestamp fallback for non-contradictory unrecognized filename formats remain unchanged.

## Verification

Deterministic tests cover both correct module/suffix pairs, both cross-module suffix mismatches with timestamp fields present, and missing instType. Exact-head Project 2 metadata-probe CI must pass before this correction is called verified.

## Scope and boundaries

Parser, tests, and documentation only. This cycle does not call OKX, follow archive URLs, download or inspect archive content, calculate market data, change the preregistration, or access the 2026-12-30 holdout. The 2026-12-31 date remains data-quality-only. Historical/PAPER only; no live trading, credentials, paid services, new dependencies, or local runtime changes.

The prior metadata result remains an availability-only PASS (16/16 expected cells); the historical schema/RPI gate remains OPEN and research-source approval remains NOT GRANTED. No archive sample is authorized by this parser correction.

Draft/unmerged; stacked directly on Project 2 cycle 283 (#875). No merge to main.
