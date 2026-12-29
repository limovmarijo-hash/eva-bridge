# Project 4 — Spiral cycle 95: fail-fast CI and stronger source-name replacement probe

## Cycle 94 audit finding

The original Windows CI log contained four errors in the new native handle-link probe. The job was nevertheless marked successful because the PowerShell step continued to later Python suites and returned the last suite's zero exit code. This was a false-green workflow.

The initial errors came from reading a path through Python's default file-open sharing while the source handle retained DELETE access. The cycle-94 follow-up added a share-delete-aware read helper; this cycle retains that helper and validates the paths without weakening the open source handle.

## Isolated test improvement

- Replace the original source pathname with `os.replace(source, displaced)` while its original handle remains open, then create a replacement file at the old name.
- Verify that a successful native link references the original object, or that the native operation fails closed without publishing anything. The replacement and displaced original must retain their exact bytes.
- Keep the existing create-if-absent collision tests and the share-delete-aware read helper.

## CI correction

The Windows PowerShell test step checks `$LASTEXITCODE` immediately after every Python suite and exits on the first failure. A later successful test can no longer mask an earlier failing suite.

## Evidence classification

Cycle 94's original green status is reclassified as **failed probe / false-green CI**. Its follow-up read-helper commit corrected the file-sharing issue, but the new fail-fast workflow and stronger source-name replacement scenario still require exact-head CI.

No production importer, ResponseTempFile helper, staging installer, local runtime, stable activation, or main changes. Draft only; no merge, secrets, paid services, new dependencies or financial activity.
