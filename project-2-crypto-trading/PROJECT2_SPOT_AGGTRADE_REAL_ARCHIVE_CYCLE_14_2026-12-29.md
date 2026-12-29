# Project 2 — cycle 14: real Spot aggTrades archive smoke

## Objective

Verify the market-specific eight-column Spot archive parser against real Binance Vision data, independently of the already verified USD-M Futures archive path.

## Test design

- Download the daily Spot `aggTrades` ZIP and official `.CHECKSUM` for BTCUSDT and SOLUSDT for 2026-12-26.
- Verify both SHA-256 sidecars before parsing.
- Parse every row through `validate_binance_aggtrade_archive.py` with `market_type=spot` and `timestamp_unit=us`.
- Retain the existing USD-M archive smoke and 30-day raw-trade/Kline reconciliation as separate evidence; this cycle does not repeat the 120-file reconciliation.

The Binance Public Data README documents Spot aggTrades as eight columns, including the best-price-match flag, and states that Spot timestamps from 2025-01-01 onward are in microseconds. It also documents that daily data becomes available the following day and that ZIP checksum sidecars are provided:
https://github.com/binance/binance-public-data/blob/master/README.md

## Acceptance

No success is claimed until the exact-head CI job downloads both real archives, validates their official checksums, and parses every record successfully. Any missing archive, checksum mismatch, ZIP CRC failure, invalid row, non-monotonic aggregate ID, or backwards timestamp fails the job closed.

Historical/PAPER-only. Public read-only data, no trading, credentials, funds, paid services, new dependencies, or main changes. Draft stacked on PR #175.
