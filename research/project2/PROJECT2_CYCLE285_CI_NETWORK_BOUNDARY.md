# Project 2 — cycle 285: separate parser CI from public metadata access

## Trigger

The exact-head cycle-284 pull-request run passed all eight deterministic tests, but its inherited cycle-281 workflow also executed the public OKX metadata query and uploaded a report. That network action was outside cycle 284's declared parser/tests/docs-only scope. The workflow's path-filtered `pull_request` trigger caused it to run automatically.

## Narrow correction

- Keep compilation and deterministic unit tests on pull requests.
- Remove the automatic `push` metadata-probe trigger.
- Permit the public metadata request only through an explicit `workflow_dispatch` input, `run_metadata_probe`, whose default is false.
- Gate both the query and artifact upload on that explicit manual input.
- Add a deterministic regression that checks the workflow boundary itself, so later PRs cannot silently reintroduce automatic network access.

The probe utility and its metadata-only capability remain available. This change does not run the probe, request OKX, follow archive URLs, download archive content, calculate market data, or access the holdout.

## Verification

The exact-head PR workflow must compile the probe and pass the full deterministic test suite without running the network step. The workflow contract test verifies that pull-request validation has no automatic push trigger and that both network query and report upload require the explicit manual dispatch input.

## Scope and preservation

Workflow, regression test and documentation only. No strategy, data, archive, credential, dependency, paid-service, local-runtime or stable Project 4 changes. Project 2 remains PAPER-only. The 2026-12-30 holdout remains locked; 2026-12-31 remains data-quality-only. The previous 16/16 availability result remains metadata-only; historical schema/RPI gate remains OPEN and research-source approval NOT GRANTED. No archive sample is authorized. No merge to `main`.

Draft/unmerged; stacked directly on Project 2 cycle 284 (#877).
