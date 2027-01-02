# Project 2 — cycle 303: compare timestamp aliases by module-local day

## Trigger

Cycle 302 now validates every present `dateTs` and `dataTs` alias and requires them to resolve to the same module-local calendar date. Its regression covered aliases with identical millisecond values, but did not explicitly lock in the intended distinction between same-day values and exact timestamp equality across both supported module timezones.

## Narrow regression

- Prove that distinct timestamp instants on the same module-local date are accepted.
- Cover module 1 (UTC+8) and module 5 (UTC).
- Prove that an alias resolving to the next module-local day is rejected, including when a filename names the prior date.
- Preserve the existing parser behavior; this cycle changes tests and the workflow path filter only.

## Verification

The exact-head Project 2 metadata parser workflow must compile the probe and pass the complete deterministic offline unittest suite. No public metadata request or archive download is performed by pull-request validation.

## Preservation

Project 2 remains PAPER-only. Historical schema/RPI gate remains OPEN; research-source approval NOT GRANTED. The 2026-12-30 holdout remains locked and 2026-12-31 remains data-quality-only. No archive sample is authorized. No market calculations, network requests, credentials, paid services, new dependencies or local runtime changes. No Project 4 changes. Draft/unmerged. No merge to `main`.

## Parent

Stacked directly on Project 2 cycle 302 (#912), commit `4565a5167f9503b95e874edf4c80f7468df70091`.
