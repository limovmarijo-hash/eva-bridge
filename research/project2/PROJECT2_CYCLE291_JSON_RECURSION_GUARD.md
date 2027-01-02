# Project 2 — cycle 291: normalize excessive JSON nesting

## Trigger

The metadata response is bounded to 1,000,000 bytes, but a small JSON document can still contain enough nested arrays or objects to exceed the standard-library decoder's recursion depth. The decoder raises `RecursionError`, which was not included in the parser's normalized invalid-response boundary.

## Narrow change

- Include `RecursionError` in the existing JSON decoding failure normalization.
- Add a deterministic offline regression using a deeply nested response smaller than the existing byte limit.
- Assert the existing bounded transport read remains exactly 1,000,001 bytes and the stable result is `metadata_response_invalid`.
- Include this cycle document in the existing parser-validation workflow path filter.

No metadata request, OKX contact, archive URL, download, market calculation, holdout access, strategy change, credentials, paid services, new dependencies or local runtime changes.

## Verification

The exact-head Project 2 parser-validation workflow must compile the probe and pass the full deterministic suite. Pull-request validation remains offline; manual metadata access and artifact upload remain gated behind the explicit workflow-dispatch input, default false.

## Preservation

Project 2 remains PAPER-only. Historical schema/RPI gate remains OPEN; research-source approval NOT GRANTED. The 2026-12-30 holdout remains locked and 2026-12-31 remains data-quality-only. No archive sample is authorized. No Project 4 changes. Draft/unmerged; stacked directly on Project 2 cycle 290 (#889). No merge to `main`.
