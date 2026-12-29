# Project 4 — Spiral cycle 95: correct the Windows handle-link probe and enforce fail-fast CI

## Cycle 94 audit finding

The Windows runner log for cycle 94 showed four errors in the new native handle-link probe. The job was nevertheless reported successful because the PowerShell step continued running later Python test commands and returned the exit code of the final successful command. This is a CI false-green, not a passing native API experiment.

The four errors occurred while Python attempted to reopen the source path while the original file handle still held DELETE access. The test should close that handle before using ordinary path-based reads to inspect the resulting files.

## Isolated test correction

- Close the source descriptor immediately after the native link call, before reading paths.
- Replace the source pathname using `os.replace(source, displaced)` while the original handle remains open, then create a replacement file at the old name.
- Verify that a successful native link points to the original object, or that a failed native operation leaves the target absent; the replacement and displaced original must both retain their exact bytes.
- Keep the existing create-if-absent collision tests.

## CI correction

The Windows PowerShell test step now checks `$LASTEXITCODE` immediately after every Python test command and exits on the first nonzero result. A later successful test can no longer hide an earlier failed suite.

## Acceptance

Cycle 94's previous green job is reclassified as **failed probe / false-green workflow**. Cycle 95 must pass the native probe itself and the fail-fast workflow before any Windows hard-link publication candidate is considered viable.

No production importer or ResponseTempFile changes, installer changes, local runtime changes, stable activation changes, or main changes. Draft only; no merge, secrets, paid services, new dependencies or financial activity.
