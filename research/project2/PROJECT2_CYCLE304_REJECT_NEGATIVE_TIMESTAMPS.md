# Project 2 — cycle 304: reject negative archive timestamps

## Trigger

Cycles 298–303 progressively hardened timestamp aliases, numeric representation, module-local day agreement and filename consistency. The current integer guard rejects booleans but still accepts a negative JSON integer. Converting a negative Unix-millisecond value can produce a plausible pre-epoch calendar date (for example, 1969-12-31), so malformed archive metadata can be treated as a parsed date when no filename is available. Negative numeric strings are already rejected by the ASCII-decimal check; integer values must follow the same rule.

## Narrow correction

- Reject integer timestamp aliases below zero.
- Preserve zero and all non-negative values.
- Cover both `dateTs` and `dataTs` in modules 1 (UTC+8) and 5 (UTC).
- Keep parser behavior otherwise unchanged; no network request or archive access.

## Verification

The exact-head Project 2 metadata parser workflow must compile the probe and pass the complete deterministic offline unittest suite. No public metadata request or archive download is performed by pull-request validation.

## Preservation

PAPER-only. Historical schema/RPI gate remains OPEN; research-source approval NOT GRANTED. The 2026-12-30 holdout remains locked and 2026-12-31 remains data-quality-only. No archive sample is authorized. No market calculations, network requests, credentials, paid services, new dependencies or local runtime changes. Draft/unmerged. No merge to `main`.

## Parent

Stacked directly on Project 2 cycle 303 (#914), commit `7b811e3e96079688b082ea77a32b24483228b12a`.
