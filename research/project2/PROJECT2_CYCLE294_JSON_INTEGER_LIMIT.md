# Project 2 — cycle 294: bound JSON integer token conversion

## Trigger

Cycle 293 hardens floating-point exponent overflow. A separate standard-library edge remains: on Python versions with the default decimal integer conversion guard, a syntactically valid JSON integer token longer than 4,300 digits raises a raw `ValueError` during decoding. The existing parser exception normalization does not catch that exception, so a bounded (under 1 MB) response can escape the stable `metadata_response_invalid` path. Python versions without the built-in guard could accept the same token, creating version-dependent behavior.

## Narrow change

- Apply an explicit 4,300-digit bound to JSON integer tokens on every supported Python version.
- Normalize an integer-conversion `ValueError` to the existing fail-closed `metadata_response_invalid` result.
- Add deterministic offline regressions for top-level array and nested oversized integer tokens.
- Preserve the 1,000,001-byte transport read bound and explicit-false public metadata/report-upload gates.

## Verification

The exact-head parser-validation workflow must compile the probe and pass the full deterministic offline suite. Pull-request validation must not execute the public metadata request or upload steps.

## Preservation

Project 2 remains PAPER-only. Historical schema/RPI gate remains OPEN; research-source approval NOT GRANTED. The 2026-12-30 holdout remains locked and 2026-12-31 remains data-quality-only. No archive sample is authorized. No OKX request, archive URL, download, market calculation, holdout access, strategy change, credentials, paid services, new dependencies or local runtime changes. Draft/unmerged, stacked directly on Project 2 cycle 293 (#896). No merge to `main`.
