# Project 4 — Spiral cycle 87: reproduce replacement between temp identity check and unlink

## Test-first question
Cycle 86 checks the private temporary pathname's device/inode and then unlinks that pathname. This cycle injects a replacement in the exact interval between those two operations: the test intercepts the cleanup unlink, replaces the temporary file, and then allows the original unlink to proceed.

## Expected finding
The cycle-86 path-based stat-then-unlink sequence is expected to remove the replacement. The test asserts that replacement content remains present. Exact-head GitHub Actions run `52443144757` confirmed the same failure on Linux/Python 3.11 and Windows: Linux ran 368 tests with this one targeted failure; Windows ran 89 focused tests with the same targeted failure. Remaining matrix jobs were cancelled after the confirmed failure. This is intentional red test-first evidence, not a passing build.

## Scope
Test-only, stacked on Project 4 cycle 86. No production Bridge code, staging installer, configuration, local runtime, stable ten-minute activation, or main changes. No merge, new dependencies, secrets, paid services, financial activity, or local Lenovo changes.

## Confirmed finding
The injected replacement is deleted by the current cleanup sequence on both Linux and Windows. The assertion fails because the replacement path no longer exists. No production fix is included in this cycle.

## Acceptance / next decision
- Exact-head Python 3.10–3.14 and Windows CI records the result.
- If reproduced, investigate a cleanup design that does not rely on a separate path identity check followed by path-based unlink.
- Do not claim a race-free sandbox or make an unverified production correction. Preserve the existing fail-closed behavior and document platform limits.
