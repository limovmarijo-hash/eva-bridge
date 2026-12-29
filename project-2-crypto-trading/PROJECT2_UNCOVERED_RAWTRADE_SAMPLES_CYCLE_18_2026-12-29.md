# Project 2 — uncovered BTC raw-trade evidence (cycle 18)

## Finding carried forward

The exact-head fourteen-day cycle-17 crosswalk (2026-12-13 through 2026-12-26) passed 8/8 CI jobs. It found 29 BTCUSDT raw trades not covered by USD-M aggTrade ID ranges. All 29 were before the first aggregate range of their daily archive; none were between ranges or after the final range. SOLUSDT had no uncovered rows. All daily reports had zero quantity/quote/price-side mismatches and no internal endpoint mismatch.

The 29 BTC rows occurred on four dates: 2026-12-15 (1), 2026-12-21 (6), 2026-12-22 (1), and 2026-12-23 (21).

## Isolated diagnostic improvement

- Preserve a bounded sample of at most 100 uncovered raw rows in each crosswalk report.
- Each sample records its bucket, trade ID, timestamp, price, quantity, quote quantity, and buyer-maker flag.
- Explicitly report the sample limit and whether truncation occurred.
- Add synthetic tests for leading/trailing uncovered rows and the 100-row cap.
- Re-run only the four BTC dates that contained uncovered rows, downloading and verifying the relevant rawTrades and aggTrades archives and official SHA-256 sidecars before parsing.
- CI asserts the known per-day counts, that all 29 rows are sampled without truncation, and that every row is classified before the first aggregate range.

## Interpretation and boundaries

This exposes exact archive-row evidence for further research; it does not identify trade type or prove why Binance omitted these rows from aggTrades. The raw archive has no explicit insurance-fund/ADL classification field in the schema used here. Do not infer missing data, corruption, market manipulation, or an execution edge from these observations.

Historical/PAPER-only. Public read-only archives and ephemeral GitHub Actions only. No live trading, funds, credentials, paid services, new dependencies, or changes to main/stable runtime. Draft only; no merge.
