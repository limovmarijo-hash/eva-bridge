# Project 2 — cycle 293: reject JSON floating-point overflow

## Trigger

Cycle 292 rejects the non-standard JSON tokens `NaN`, `Infinity`, and `-Infinity`. A separate decoder edge remains: syntactically valid exponent notation such as `1e9999` is converted by Python's default float parser to positive infinity (and `-1e9999` to negative infinity). This silently admits a non-finite numeric value despite the strict-constant hook.

## Narrow change

- Add a `parse_float` hook that converts JSON floating-point tokens and rejects values that are not finite in Python's numeric representation.
- Normalize overflow to the existing fail-closed `metadata_response_invalid` result.
- Add offline regressions for positive, negative, and nested exponent overflow.
- Preserve the exact 1,000,001-byte transport read bound and the explicit-false network/upload workflow gates.

No metadata request, OKX contact, archive URL, download, market calculation, holdout access, strategy change, credentials, paid services, new dependencies or local runtime changes.

## Verification

The exact-head Project 2 parser-validation workflow must compile the probe and pass the full deterministic offline suite. Public metadata access and report upload remain gated behind the explicit workflow-dispatch input, default false.

## Preservation

Project 2 remains PAPER-only. Historical schema/RPI gate remains OPEN; research-source approval NOT GRANTED. The 2026-12-30 holdout remains locked and 2026-12-31 remains data-quality-only. No archive sample is authorized. No Project 4 changes. Draft/unmerged; stacked directly on Project 2 cycle 292 (#892). No merge to `main`.
