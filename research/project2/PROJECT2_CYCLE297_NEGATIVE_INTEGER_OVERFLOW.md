# Project 2 — cycle 297: reject oversized negative JSON integers

## Trigger

Cycle 296 now proves that a leading minus sign is not counted as a decimal digit when accepting the inclusive 4,300-digit boundary. The complementary rejection contract should be explicit too: a negative token with 4,301 decimal digits must remain invalid.

## Narrow change

- Extend the existing deterministic offline oversized-integer regression with a negative 4,301-digit token.
- Keep the existing positive top-level and nested over-limit cases.
- Require the same stable `metadata_response_invalid` result and exact 1,000,001-byte bounded read.

Test and documentation only. No production parser changes, network requests, archive downloads, market calculations, holdout access, strategy changes, credentials, paid services, new dependencies or local runtime changes.

Project 2 remains PAPER-only. Historical schema/RPI gate remains open; research-source approval is not granted. No archive sample is authorized. Draft/unmerged, stacked directly on cycle 296 (#901). No merge to `main`.
