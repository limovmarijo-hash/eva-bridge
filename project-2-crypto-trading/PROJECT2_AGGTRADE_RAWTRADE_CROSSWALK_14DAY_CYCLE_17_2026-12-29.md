# Project 2 — fourteen-day USD-M aggTrade/raw-trade crosswalk (cycle 17)

## Purpose

Cycle 16 ran the existing diagnostic across seven consecutive UTC daily archive pairs (2026-12-20 through 2026-12-26) for BTCUSDT and SOLUSDT. Cycle 17 extends the same unchanged diagnostic to fourteen consecutive days (2026-12-13 through 2026-12-26), testing whether the observed ID-range, quantity, price/side and timestamp behaviour persists across a longer sample and more daily archive boundaries.

This is a diagnostic crosswalk only. It is not a Kline reconciliation and does not assume aggTrades and rawTrades are interchangeable.

## Method

For each symbol and each UTC day, exact-head CI:
- downloads rawTrades and USD-M aggTrades ZIP archives and their official SHA-256 sidecars;
- verifies both checksums before parsing;
- runs the existing streaming crosswalk diagnostic without changing its logic;
- retains boundary observations, uncovered raw rows, ID-span gaps and nonmatching rows as measured diagnostics rather than silently discarding them.

The existing Python 3.10–3.14 synthetic matrix and Windows path-guard job remain enabled. The separate 30-day raw-trades/Kline reconciliation is not repeated by this cycle.

## Interpretation

The diagnostic measures archive-level relationships only. A successful run does not establish aggTrade/rawTrade interchangeability, execution completeness, Kline equivalence, strategy profitability or a trading edge. Any internal endpoint or quantity anomalies remain review signals; archive-boundary observations are not automatically treated as corruption.

Historical/PAPER-only. Public read-only Binance Vision archives and ephemeral GitHub Actions only. No live orders, funds, credentials, exchange accounts, paid services, new dependencies or changes to main or the stable runtime.

## Verification

Exact-head GitHub Actions verification is pending. No result is claimed until all required Python, Windows and both real-data jobs complete successfully.
