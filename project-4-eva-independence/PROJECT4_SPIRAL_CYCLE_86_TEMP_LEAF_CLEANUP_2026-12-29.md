# Project 4 — Spiral cycle 86: preserve a replacement at the private temp name

## Test-first finding
Cycle 85 verifies the published inbox leaf at its final observation point. The importer then removes its private temporary pathname in a finally block. This cycle injects a concurrent replacement of that temporary pathname after the final published-target identity check and before cleanup.

The regression asserts that cleanup must not delete a different file that has reused the private temporary name. It is intentionally test-only: no production Bridge code, installer, configuration, local runtime, or stable activation changes.

## Verification status
Pending exact-head GitHub Actions. A failing regression is expected against the cycle-85 implementation and is evidence for a separate isolated correction, not a production-ready change.

## Scope and limits
The test addresses replacement before cleanup's identity decision. It does not claim that a path-based stat-then-unlink sequence is race-free; the correction must document any remaining platform boundary. No merge, no main changes, no paid services, new dependencies, secrets, financial activity, or local Lenovo changes.
