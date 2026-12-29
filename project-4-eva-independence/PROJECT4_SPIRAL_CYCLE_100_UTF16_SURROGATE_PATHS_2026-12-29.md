# Project 4 — Spiral cycle 100: UTF-16 surrogate-pair path sizing

## Finding

Cycle 95 added Unicode publication coverage for Croatian diacritics. Those characters are in the Basic Multilingual Plane and occupy one UTF-16 code unit each. On Windows, supplementary-plane characters (for example 🧭) occupy two UTF-16 code units while Python `len()` counts one Unicode code point.

The native `FileLinkInformationEx` and `FileRenameInfoEx` buffers were sized using Python character counts, while their `FileNameLength` fields correctly used UTF-16 byte lengths. A supplementary-plane character could therefore make the native structure's filename buffer too small, breaking publication or safe temporary-link cleanup.

## Isolated correction

- Size the Windows native filename arrays from the encoded UTF-16-LE byte length divided by two, plus one WCHAR of spare terminator capacity.
- Keep `FileNameLength` equal to the exact UTF-16 byte length, excluding the spare terminator.
- Extend the existing cross-platform Unicode filesystem regression so the private directory, inbox directory and published filename include a supplementary-plane character and Croatian diacritics.
- No changes to handle identity checks, native link flags, cleanup semantics, installer pins, activation, or stable runtime.

## Verification required

Exact-head GitHub Actions must pass Python 3.10–3.14 and Windows. The Windows job must execute the Unicode publication and handle-bound cleanup test, not merely skip it. Hosted Windows CI does not replace a local Windows 10 Home build 19045 test.

Draft only; no merge to main, no local install, no secrets, paid services, new dependencies, or financial activity.
