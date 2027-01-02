# Project 2 — cycle 288: reject duplicate JSON object keys in metadata responses

## Trigger

The cycle-287 parser validation hardens the manual metadata-query and artifact-upload workflow gates. A separate source review found that Python's default `json.loads` accepts duplicate object keys and silently keeps one value. A malformed or ambiguous public metadata response could therefore be interpreted differently by different JSON consumers.

## Narrow correction

- Parse each JSON object with a standard-library `object_pairs_hook` that rejects a repeated key.
- Apply the rule recursively, including nested objects such as `data[].details`.
- Normalize duplicate-key failures to the existing `metadata_response_invalid` result.
- Add deterministic top-level and nested duplicate-key regressions.
- Preserve the existing valid-response path, response-size limit, manual-dispatch network gate, default-false input, and exact artifact-path gate.

The regression uses synthetic bytes and an injected opener. It does not contact OKX, download archives, or access market data.

## Verification

The exact-head workflow must compile the probe and pass the full deterministic suite, including both duplicate-key cases. The metadata-query and upload steps must remain skipped during pull-request validation.

## Preservation

Project 2 remains historical/PAPER-only. The historical schema/RPI gate remains OPEN and research-source approval remains NOT GRANTED. The 2026-12-30 holdout remains locked; 2026-12-31 remains data-quality-only. No archive sample is authorized. No live orders, credentials, paid services, new dependencies, or local runtime changes. No Project 4 changes. Draft/unmerged, stacked on Project 2 cycle 287 (#883); no merge to `main`.
