# Project 2 — Bybit Linear archive index recheck (2027-01-01)

## Purpose and scope

This is a documentation-only availability check for the Bybit Linear archive pair used by the current `bybit_btc_daily_archive_audit.py` source. That source constructs trade URLs under `public.bybit.com/trading/<SYMBOL>/` and order-book URLs under `quote-saver.bycsi.com/orderbook/linear/<SYMBOL>/`.

This check is deliberately separate from the Spot index refresh in Project 2 cycle 218 (#709). Spot and Linear are different market datasets and must not be interchanged.

## Directory-index evidence

The following public directory listings were opened on 2027-01-01:

- BTCUSDT Linear order book: https://quote-saver.bycsi.com/orderbook/linear/BTCUSDT/
- SOLUSDT Linear order book: https://quote-saver.bycsi.com/orderbook/linear/SOLUSDT/
- BTCUSDT Linear trades: https://public.bybit.com/trading/BTCUSDT/
- SOLUSDT Linear trades: https://public.bybit.com/trading/SOLUSDT/

The latest filenames visible in the indexes at this check were:

| Dataset | Latest listed date |
|---|---:|
| BTCUSDT Linear ob200 | 2026-12-30 |
| SOLUSDT Linear ob200 | 2026-12-30 |
| BTCUSDT Linear trades | 2026-12-31 |
| SOLUSDT Linear trades | 2026-12-31 |

The latest jointly listed date with both trade and order-book filenames for both symbols is therefore **2026-12-30**.

Exact 2026-12-30 order-book candidates:

- https://quote-saver.bycsi.com/orderbook/linear/BTCUSDT/2026-12-30_BTCUSDT_ob200.data.zip
- https://quote-saver.bycsi.com/orderbook/linear/SOLUSDT/2026-12-30_SOLUSDT_ob200.data.zip

Exact 2026-12-30 trade candidates:

- https://public.bybit.com/trading/BTCUSDT/BTCUSDT2026-12-30.csv.gz
- https://public.bybit.com/trading/SOLUSDT/SOLUSDT2026-12-30.csv.gz

## Acquisition attempt and limits

The four exact 2026-12-30 candidate URLs were attempted independently from the available runtime using HTTP HEAD. All four failed at DNS resolution before an HTTP response. The two order-book ZIP URLs were also opened through the web retrieval route and returned inaccessible responses.

Consequently:

- downloaded trade files: 0;
- downloaded order-book files: 0;
- verified SHA-256 checksums: 0;
- inspected archive members or CSV rows: 0;
- validated book sequence continuity or trade/book synchronization: 0;
- markouts, replay, backtest, walk-forward, or PnL calculations: none.

A directory filename is availability evidence only. It does not prove that the file can be downloaded, is complete, passes CRC/checksum validation, contains valid rows, or is synchronized with another archive.

## Research gate

Do not start event replay, markout calculation, strategy selection, or holdout analysis until the exact trade and order-book bytes are acquired, hashed, and passed through the existing manifest, schema, timestamp, sequence, and synchronization checks.

This record does not change any strategy, fees, replay thresholds, holdout protocol, credentials, dependencies, local runtime, or trading behavior. Historical/PAPER-only. No live orders or funded activity.
