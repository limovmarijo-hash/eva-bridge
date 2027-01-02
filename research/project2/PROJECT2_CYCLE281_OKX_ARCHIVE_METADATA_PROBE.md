# Project 2 — cycle 281: execute the OKX archive metadata availability gate

## Purpose

Run the exact metadata-only availability query identified in cycle 280 for the approved training window. This is a bounded public metadata request, not an archive acquisition or a market-data calculation.

## Query contract

- Endpoint: `GET https://www.okx.com/api/v5/public/market-data-history`.
- Instrument type: `SWAP`.
- Families: `BTC-USDT` and `SOL-USDT`.
- Modules: `1` (tick-by-tick trade history) and `5` (5000-level order-book history).
- Date aggregation: daily.
- Dates: 2026-12-26 through 2026-12-29 inclusive.
- Module 1 query timestamps use the documented UTC+8 convention; module 5 uses UTC.
- Two requests total, using the public endpoint without credentials.

## Safety and output

The probe reads only the JSON file-listing response. It does not follow returned URLs, download ZIP archives, inspect archive contents, create market-data datasets, calculate features, touch the holdout, or change any strategy. The report records filenames, date labels, reported sizes, missing family/date cells, and unparseable metadata records. It deliberately omits download URLs.

The parser does not count an unparseable file date as coverage. Empty cells remain explicit. API errors or malformed responses fail the job rather than producing a success-shaped report.

## Verification

A deterministic unittest suite validates module-specific timestamp boundaries, the family/date coverage grid, explicit missing cells, unparseable dates, invalid query ranges, and the metadata-only endpoint path. Dedicated GitHub Actions runs the unit tests and then makes the two public metadata requests. The resulting JSON report is uploaded as a short-retention artifact; no raw market data is uploaded.

Do not approve OKX as a research source from metadata availability alone. Module 1 trade schema, module 5 book schema, RPI quantities/provenance, exact decimals, and cross-channel sequence semantics remain unverified. Any bounded archive sample requires a separate decision.

## Preserved boundaries

- Candidate holdout 2026-12-30 remains locked.
- 2026-12-31 remains data-quality-only.
- Project 2 remains PAPER-only.
- No live capture, trading, credentials, paid data, new dependencies, or local runtime changes.
- No merge to `main`.

Stacked on Project 2 cycle 280 (#870).
