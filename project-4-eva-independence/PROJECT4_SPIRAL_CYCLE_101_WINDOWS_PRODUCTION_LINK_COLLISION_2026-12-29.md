# Project 4 — Spiral cycle 101: production Windows no-replace collision

Date: 2026-12-29

## Starting evidence

Cycle 100 verified UTF-16 filename sizing for the native Windows publication and cleanup structures. The exact-head cycle-100 CI passed the Python 3.10–3.14 matrix and Windows/PowerShell checks.

The production `ResponseTempFile._publish_windows` helper uses `FileLinkInformationEx` with flags zero, which is intended to create the final response link only when the target does not already exist. Existing-target/no-replace behavior was covered by Linux O_TMPFILE tests and separate native rename prototypes, but the production Windows helper did not yet have a focused occupied-target regression.

## Isolated cycle-101 regression

Add a Windows-only test against the actual production `ResponseTempFile` helper:

- Create a pre-existing target with known bytes.
- Create and fsync a distinct temporary response payload.
- Require publication to reject the occupied target with `FileExistsError`.
- Require the pre-existing target bytes to remain unchanged.
- Require the temporary source path and payload to remain intact after the rejected publication.
- Require the still-open temporary source to clean up safely after the collision.
- Reopen the target and confirm its original bytes remain unchanged; confirm the private temporary path is gone and the helper is closed.

No production code, installer pin, activation, stable runtime, or main changes.

## Acceptance gate

Require exact-head Project 4 portable-core CI on Python 3.10–3.14 and Windows. The Windows job must execute the new production-helper collision test, not skip it. Preserve all existing response-temp, inbox-race, and cycle-100 Unicode tests.

A passing test proves only this specific no-replace collision and cleanup behavior on the hosted Windows runner. It does not establish a complete filesystem security guarantee or local Lenovo verification.

## Safety boundary

Test and documentation only. Draft only; no merge to main, no local Lenovo deployment, no stable runtime changes, no secrets, paid services, new dependencies, or financial activity.
