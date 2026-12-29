# Project 4 — Spiral cycle 96: bind publication to the opened target directory

## Why this test is next

Cycle 95 demonstrates that the native NT link operation can publish from the original source file handle after its source pathname is renamed and reused. The destination directory is also supplied by a handle through `RootDirectory`, but cycle 95 did not test whether that handle remains authoritative when the directory pathname itself is replaced.

## Isolated probe

Adds two Windows-only tests, one for `FileLinkInformation` (class 11) and one for `FileLinkInformationEx` (class 72):
1. Open the inbox directory with add-file, read-attributes, and delete sharing/access.
2. Rename the opened directory to a displaced path while retaining its handle.
3. Create a different directory at the original inbox pathname.
4. Publish using the original directory handle.
5. Require the new hard link to appear inside the displaced original directory and never inside the replacement directory.

This verifies destination-directory identity independently from source-file identity. The helper is test-only; no production code is changed.

## Exact-head verification

GitHub Actions run 52448846339 completed successfully: all six required jobs passed (Python 3.10–3.14 and Windows). The Windows native probe ran **8/8 tests successfully**, including both information classes publishing only into the originally opened directory after its pathname was moved and replaced. The same test suite also passed the source-path replacement and no-overwrite collision cases.

## Boundaries

A pass on GitHub Windows runners remains experimental evidence only. Before production integration, the exact helper still needs local Windows 10 verification and importer-level tests for path replacement, collision, cleanup, and failure handling.

No production importer, temp helper, installer, stable activation, local Lenovo, or main changes. Draft only; no merge, secrets, paid services, new dependencies or financial activity.
