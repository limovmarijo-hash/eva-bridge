# Project 2 — cycle 289: cover malformed UTF-8 and response-size boundaries

## Trigger

Cycle 288 adds recursive duplicate-key rejection to the OKX metadata JSON parser. Review of the same parsing boundary found two existing fail-closed branches that lacked direct deterministic regressions: invalid UTF-8 input and a response exceeding the one-megabyte limit.

## Narrow regression

- Supply invalid UTF-8 bytes through an injected response opener and require the existing `metadata_response_invalid` result.
- Supply 1,000,001 bytes and require `metadata_response_too_large` before JSON decoding.
- Keep both tests offline and deterministic; do not contact OKX.

No production parser behavior changes. No metadata request, archive URL, download, market calculation, holdout access, strategy change, credentials, paid services, new dependencies or local runtime changes.

## Verification

The exact-head Project 2 parser-validation workflow must compile the probe and pass the full deterministic suite. The workflow path filter includes this cycle document. Manual network-query and artifact-upload steps remain gated behind the explicit workflow-dispatch input, default false.

## Preservation

Project 2 remains PAPER-only. Historical schema/RPI gate remains OPEN; research-source approval NOT GRANTED. The 2026-12-30 holdout remains locked and 2026-12-31 remains data-quality-only. No archive sample is authorized. No Project 4 changes. Draft/unmerged; stacked directly on Project 2 cycle 288 (#887). No merge to `main`.
