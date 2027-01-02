# Project 2 — cycle 301: cross-check OKX archive filename and date timestamp

## Trigger

Cycle 300 tightened textual timestamp parsing to ASCII decimal. A separate metadata-integrity gap remains: `_file_date` returns a date parsed from the archive filename before checking the accompanying `dateTs` field. A contradictory timestamp can therefore be hidden by an otherwise valid filename and incorrectly count toward archive coverage.

The official OKX historical-market-data response defines `dateTs` as the archive data date in Unix milliseconds. Its timezone contract is UTC+8 for module 1 and UTC for module 5.

## Narrow correction

- Parse the filename date and present `dateTs` (or legacy `dataTs`) independently.
- When both are present, require the dates to agree under the module-specific timezone.
- Treat a present but invalid timestamp as contradictory metadata; do not let a valid filename hide it.
- Preserve filename-only and timestamp-only compatibility when the other field is absent.
- Keep module-specific archive suffix validation and the existing ASCII/size bounds.

## Verification

The exact-head Project 2 parser workflow must compile the probe and pass the full offline unittest suite. Tests cover agreeing and conflicting module-1/module-5 dates, invalid present timestamps, and timestamp-only fallback. Pull-request validation must not make public metadata requests or download archive contents.

## Preservation

Project 2 remains PAPER-only. Historical schema/RPI gate remains OPEN; research-source approval NOT GRANTED. The 2026-12-30 holdout remains locked and 2026-12-31 remains data-quality-only. No archive sample is authorized. No market calculations, network requests, credentials, paid services, new dependencies or local runtime changes. No Project 4 changes. Draft/unmerged. No merge to `main`.

## Primary reference

- OKX V5 API — Get historical market data: https://www.okx.com/docs-v5/en/#public-data-rest-api-get-historical-market-data
