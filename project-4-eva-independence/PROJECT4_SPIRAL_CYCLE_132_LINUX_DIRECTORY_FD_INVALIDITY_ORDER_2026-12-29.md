# Project 4 — Spiral cycle 132: verify Linux directory descriptor invalidity before descriptor reuse

## Finding
The Linux publication path closes a directory descriptor in `_publish_linux()` after the target has been linked. Existing post-close regressions read the published target immediately after the close exception. That read opens a file and can reuse the just-closed directory descriptor number, so a later invalidity check would be unreliable or absent.

Cycle 131 corrected the analogous ordering for the temporary-file descriptor. This cycle applies the same independently scoped check to the directory descriptor used by publication.

## Isolated test
- Exercise ordinary `RuntimeError` and the three process-control exceptions: `KeyboardInterrupt`, `SystemExit`, and `GeneratorExit`.
- Perform the real directory-descriptor close before raising.
- Verify exactly one close attempt and that publication state is retained.
- Call `os.fstat(closed_directory_fd)` and require `OSError` before opening/reading the published target.
- Then verify the target still contains byte-identical payload data.
- Linux-only because the publication test uses `O_TMPFILE`.

## Scope and protection
Test-only Spiral follow-up; no production code changes. No merge to `main`, no Lenovo deployment, no stable Bridge/activation/scheduler/database/model changes, no secrets, paid services, or new dependencies. Draft only.

## Verification
Use the existing exact-head Project 4 portable-core, directory/initial descriptor cleanup, and native-handle CI workflows. Report only completed exact-head results. CI does not establish local Lenovo UI behavior.
