# Project 2 — cycle 292: reject non-standard JSON numeric constants

## Trigger

Python's standard JSON decoder accepts the non-standard numeric tokens `NaN`, `Infinity`, and `-Infinity` by default. This means a response can pass the existing UTF-8, duplicate-key, byte-size, and nesting checks while still not being valid strict JSON.

## Narrow change

- Supply a dedicated `parse_constant` hook that rejects all three non-standard numeric tokens.
- Normalize this failure to the existing fail-closed `metadata_response_invalid` result.
- Add deterministic offline regressions for all three tokens and a nested occurrence.
- Preserve the exact 1,000,001-byte transport read bound and the explicit-false network/upload workflow gates.

No OKX request, archive URL, download, market calculation, holdout access, strategy change, credentials, paid services, new dependencies or local runtime changes.

## Verification

The exact-head Project 2 parser-validation workflow must compile the probe and pass the full deterministic suite. Pull-request validation remains offline; manual metadata access and report upload remain gated behind the explicit workflow-dispatch input, default false.

## Preservation

Project 2 remains PAPER-only. Historical schema/RPI gate remains OPEN; research-source approval NOT GRANTED. The 2026-12-30 holdout remains locked and 2026-12-31 remains data-quality-only. No archive sample is authorized. No Project 4 changes. Draft/unmerged; stacked directly on Project 2 cycle 291 (#891). No merge to `main`.
