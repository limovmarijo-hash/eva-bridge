# Project 2 — cycle 290: verify the exact metadata response-size boundary

## Trigger

Cycle 289 proves that a response of 1,000,001 bytes is rejected. The complementary boundary was not yet directly tested: a valid response of exactly 1,000,000 bytes must remain accepted.

## Narrow regression

- Pad a valid JSON object with JSON whitespace to exactly 1,000,000 bytes.
- Require successful decoding of the unchanged payload.
- Assert the transport read limit remains 1,000,001 bytes, so the parser can distinguish the maximum accepted size from overflow without reading an unbounded response.
- Keep the test deterministic and offline; do not contact OKX.

No production parser behavior changes. No metadata request, archive URL, download, market calculation, holdout access, strategy change, credentials, paid services, new dependencies or local runtime changes.

## Verification

The exact-head Project 2 parser-validation workflow must compile the probe and pass the full deterministic suite. Its path filter includes this cycle document. Manual network-query and artifact-upload steps remain gated behind the explicit workflow-dispatch input, default false.

## Preservation

Project 2 remains PAPER-only. Historical schema/RPI gate remains OPEN; research-source approval NOT GRANTED. The 2026-12-30 holdout remains locked and 2026-12-31 remains data-quality-only. No archive sample is authorized. No Project 4 changes. Draft/unmerged; stacked directly on Project 2 cycle 289 (#888). No merge to `main`.