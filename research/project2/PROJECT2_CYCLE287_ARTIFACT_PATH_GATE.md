# Project 2 — cycle 287: bind artifact existence gate to uploaded path

## Trigger

Static review of cycle 286 found that the regression verifies that the metadata-upload step contains a manual-dispatch condition with a `hashFiles(...)` expression and that the upload action occurs in that step. It does not verify that the path checked by `hashFiles()` is the same file passed to the upload action. A future workflow edit could guard one file while uploading another.

## Narrow correction

- Require the artifact-existence expression to name the exact generated metadata report.
- Require the upload step's `with.path` to name that same report.
- Require the upload path to occur exactly once in the workflow.
- Keep the existing manual-dispatch gate, default-false input, exact named-step checks, and pull-request parser-only behavior unchanged.

The regression uses only Python's standard library. It does not execute the metadata probe, contact OKX, download archives, or access the holdout.

## Verification

The exact-head Project 2 workflow must compile the probe and pass the deterministic unit suite. The regression must fail if the existence check and upload path diverge.

## Preservation

Test and documentation only. No strategy, data, archive, credential, dependency, paid-service, holdout or local-runtime changes. Project 2 remains PAPER-only. Historical schema/RPI gate remains OPEN; research-source approval NOT GRANTED. The 2026-12-30 holdout remains locked and 2026-12-31 remains data-quality-only. No archive sample is authorized. No Project 4 changes. Draft/unmerged, stacked directly on Project 2 cycle 286 (#882). No merge to `main`.
