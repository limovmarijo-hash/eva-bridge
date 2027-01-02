# Project 2 — cycle 299: bound numeric-string archive timestamps

## Trigger

Cycle 298 verifies that JSON boolean timestamps cannot be interpreted as integer milliseconds. A source audit found that textual `dateTs`/`dataTs` values bypass the JSON `parse_int` guard: an oversized digit string can raise Python's process-dependent integer-conversion `ValueError`, while digit-like Unicode text can also satisfy `str.isdigit()` but fail `int()`.

## Narrow correction

- Apply the existing 4,300-decimal-digit ceiling to numeric timestamp strings.
- Normalize conversion failures to an unparsed date (`None`) instead of allowing an exception to escape listing collection.
- Add deterministic offline coverage for a 4,301-digit string and a digit-like non-convertible Unicode string.
- Require both cases to remain explicit missing coverage and never set `coverage_complete`.

## Verification

The exact-head Project 2 metadata parser workflow must compile the probe and pass the complete offline unit suite. Public metadata access and artifact upload remain skipped for pull-request validation.

## Preservation

Project 2 remains PAPER-only. Historical schema/RPI gate remains OPEN; research-source approval NOT GRANTED. The 2026-12-30 holdout remains locked and 2026-12-31 remains data-quality-only. No archive sample is authorized. No market calculations, network requests, credentials, paid services, new dependencies or local runtime changes. No Project 4 changes. Draft/unmerged. No merge to `main`.
