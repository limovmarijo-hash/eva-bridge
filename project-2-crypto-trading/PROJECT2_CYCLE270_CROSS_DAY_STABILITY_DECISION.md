# Project 2 — cycle 270: close cross-day book-pressure training diagnostic

## Decision

The cycle-269 cross-day audit is closed as **no-go for strategy promotion**. The preregistered microprice-displacement and five-level-depth-imbalance training diagnostic does not clear the unchanged 24 bp hurdle in any of its 36 instrument/feature/latency/horizon cells.

This is a decision about this fixed training diagnostic only. It is not a claim that every possible book-pressure or execution hypothesis has been tested.

## Independently reviewed evidence

The exact-head cycle-269 workflow completed successfully on commit `602134add05ffb5a2bb8bb0ceaf3cd881677bb3e`:

- 10/10 unit-test matrix jobs passed (Windows and Ubuntu, Python 3.10–3.14).
- The full eight-archive replay and cross-day audit job passed.
- The downloaded aggregate ZIP passed CRC verification; its JSON parsed successfully.
- The report declares eight archives and 36 cells; the downloaded artifact independently contains exactly 36 cells.
- Every cell uses matching signal, random-control and always-long sample counts within each archive, as enforced by the audit implementation.
- Independent Decimal recomputation found 0/36 cells above the 24 bp hurdle. Net means range from -25.717989 to -23.804655 bp.
- Gross signal means range from -1.717989 to +0.195345 bp.
- Signal gross mean exceeds the random-direction control in 34/36 cells and always-long in 35/36 cells; this relative advantage is far below the fixed cost hurdle.
- Daily sign coverage is mixed: 12 cells are positive on all four training days, 18 are negative on all four, and 6 are positive on three days and negative on one.

The aggregate artifact SHA-256 is `7f1ee02e51b7011012bb6440da2de1352f08423fbebd3bfe1ec498f8d5251a0b`.

## Interpretation

The relative gross advantage over controls is not sufficient evidence of an economically viable signal. The unchanged 24 bp hurdle remains decisive. No feature, instrument, latency or horizon is selected for promotion. Do not tune against these observed outcomes or reinterpret this training sample as validation.

This cycle is a documentation-only decision record. It does not alter strategy code, archive selection, replay logic, data acquisition or execution assumptions.

## Data and operating boundaries

- Historical/PAPER only; no live orders or account endpoints.
- The 2026-12-30 candidate holdout remains locked and untouched.
- 2026-12-31 remains data-quality-only and untouched.
- No credentials, paid data, new dependencies or local runtime changes.
- No merge to `main`.

Draft/unmerged; stacked directly on Project 2 cycle 269 (#846). Exact-head CI and independent review are required before marking this decision record verified.
