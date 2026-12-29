# Project 4 — Spiral cycle 93: direct-handle receipt round-trip prototype

Date: 2026-12-29

## Starting evidence and unresolved boundary

Cycle 92 independently passed the isolated Linux unnamed-temp probes and Windows direct handle-rename publication probe (2/2). The full Project 4 workflow remains red on the existing cycle-87 path-based temporary-name cleanup race: the test replaces the temporary pathname after the implementation's identity check and before its pathname unlink, and the replacement file is removed.

That failure is not suppressed, skipped, or rewritten in this cycle. Production importer behavior remains unchanged.

## Cycle 93 isolated extension

Add a separate Windows prototype test for the completed response receipt rather than an arbitrary byte payload. For both documented rename information classes, it checks:

- A pre-existing destination is not replaced.
- The failed no-replace attempt leaves the source receipt and destination bytes intact.
- The source handle closes after the rejected attempt.
- After removing the test-owned collision, a newly opened handle can publish the same completed receipt.
- The source temporary pathname disappears after successful rename.
- The handle closes, the final receipt can be reopened and parsed as JSON, all receipt fields and UTF-8 Croatian text round-trip exactly, and the response SHA-256 matches.

The test is isolated from eva_local_bridge.py and does not claim importer integration or a complete filesystem security solution.

## Acceptance gate

Require exact-head Windows CI for both FileRenameInfo (class 3) and FileRenameInfoEx (class 22). Keep cycle-87 regression and cycle-90 rejected experiments unchanged. A passing prototype is evidence only for this direct publication path; it is not permission to integrate it into production.

Further work must still prove normal importer integration, safe failure recovery across importer exceptions, and the full response-inbox/state-store confirmation round trip.

## Safety boundary

Test and documentation only. No production importer, installer, configuration, local Lenovo deployment, stable Bridge runtime, or main changes. No secrets, paid services, new dependencies, or financial activity. Draft only; no merge.
