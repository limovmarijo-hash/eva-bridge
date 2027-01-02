# Project 2 — cycle 302: validate every present archive-date alias

## Trigger

Cycle 301 now checks an archive filename against its timestamp, but the implementation selects `dateTs` when that key exists and otherwise falls back to legacy `dataTs`. A payload containing both keys can therefore hide a contradictory or invalid legacy alias behind a valid current alias.

## Narrow correction

- Parse every present `dateTs` and `dataTs` field independently.
- Require all present aliases to be valid and resolve to the same module-local calendar date.
- Require that date to agree with the archive filename when the filename is present.
- Preserve filename-only and single-timestamp compatibility when other fields are absent.
- Keep ASCII-decimal and integer-size bounds and module-specific timezone behavior.

## Verification

The exact-head Project 2 metadata parser workflow must compile the probe and pass the full offline unittest suite. Tests cover agreeing aliases, conflicting aliases, invalid secondary aliases, and alias conflicts without a filename. Pull-request validation must not make public metadata requests or download archive contents.

## Preservation

Project 2 remains PAPER-only. Historical schema/RPI gate remains OPEN; research-source approval NOT GRANTED. The 2026-12-30 holdout remains locked and 2026-12-31 remains data-quality-only. No archive sample is authorized. No market calculations, network requests, credentials, paid services, new dependencies or local runtime changes. No Project 4 changes. Draft/unmerged. No merge to `main`.

## Parent

Stacked directly on Project 2 cycle 301 (#910), commit `3728e82199e2051162b56ef92ae21c163573487a`.
