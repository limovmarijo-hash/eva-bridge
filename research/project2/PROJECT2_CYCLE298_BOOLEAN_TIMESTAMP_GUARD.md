# Project 2 — cycle 298: reject boolean archive timestamps

## Trigger

The metadata parser correctly excludes booleans from integer timestamps because Python treats `bool` as a subclass of `int`. This small but important type boundary was implemented in `_file_date` but did not yet have a direct regression proving that JSON `true` and `false` cannot be interpreted as epoch milliseconds or count toward historical coverage.

## Narrow regression

- Exercise both boolean timestamp values through the existing listing collector.
- Require the record to remain unparsed and its expected family/date cell to remain missing.
- Require `coverage_complete` to remain false.
- Keep the test deterministic and offline; no production parser change.

## Verification

The exact-head Project 2 parser-validation workflow must compile the probe and pass the complete offline unit suite. Public metadata access and artifact upload must remain skipped for pull-request validation.

## Preservation

Project 2 remains PAPER-only. Historical schema/RPI gate remains OPEN; research-source approval NOT GRANTED. The 2026-12-30 holdout remains locked and 2026-12-31 remains data-quality-only. No archive sample is authorized. No market calculations, network requests, credentials, paid services, new dependencies or local runtime changes. No Project 4 changes. Draft/unmerged. No merge to `main`.
