# Project 2 — cycle 286: bind network gates to their exact workflow steps

## Trigger

Static review of cycle 285 found that its workflow regression asserted that the metadata and artifact gate expressions existed somewhere in the workflow, but did not prove that each expression guarded the corresponding network or upload step. A future edit could move a gate to an unrelated step while leaving the test green.

## Narrow correction

- Extract the exact named metadata-query and artifact-upload step blocks from the workflow text.
- Require the manual-dispatch condition inside the metadata-query step itself.
- Require the separate manual-dispatch plus generated-report condition inside the artifact-upload step itself.
- Require the network command and upload action to occur exactly once and inside their corresponding guarded steps.
- Keep the existing default-false manual input, pull-request parser validation, and no-automatic-push boundary unchanged.

The regression uses only Python's standard library. It does not execute the metadata probe or contact OKX.

## Verification

The exact-head Project 2 workflow must compile the probe and pass the full deterministic suite. The new regression must fail if either condition is moved away from its protected step, or if an unguarded duplicate network/upload action is introduced.

## Preservation

Test and documentation only. No strategy, data, archive, credential, dependency, paid-service, holdout or local-runtime changes. Project 2 remains PAPER-only. Historical schema/RPI gate remains OPEN; research-source approval NOT GRANTED. The 2026-12-30 holdout remains locked and 2026-12-31 remains data-quality-only. No archive sample is authorized. No Project 4 changes. Draft/unmerged, stacked directly on Project 2 cycle 285 (#880). No merge to `main`.
