# Project 4 — Spiral cycle 86: preserve a replacement at the private temp name

## Test-first finding
The exact-head regression replaces the private temporary pathname after the final published-target identity observation but before the importer's finally cleanup. On the cycle-85 implementation, the replacement was deleted by the unconditional pathname unlink. GitHub Actions reproduced the failure on Windows (Python 3.12) and Linux (Python 3.14); remaining matrix jobs were cancelled after the confirmed failure.

## Isolated correction
The importer now performs a no-follow identity check on the temporary pathname and unlinks it only if its device/inode still match the temporary file created by this import. A replaced leaf is left untouched. The test remains unchanged and is retained as the acceptance regression. The staging installer source pin is updated to immutable source commit 942b7ae3d4bb6a64fc37f0a2175e332a27cce535 and bridge blob 7232f72aeb6e3d03806e9ebb3fda952e82c9b305; no installation is performed.

## Verification status
Correction is pending exact-head GitHub Actions across Python and Windows jobs. No claim of success until those jobs complete.

## Scope and limits
This closes the demonstrated replacement-before-cleanup-check case. A path-based stat-then-unlink sequence still has a residual race if replacement occurs between the identity check and unlink; this is not a race-free filesystem sandbox and does not establish a general hostile-writer boundary. No local installation, stable runtime, configuration, activation, merge, or main changes. No new dependencies, secrets, paid services, or financial activity.
