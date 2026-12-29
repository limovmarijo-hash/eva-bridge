# Project 2 — cycle 40: Bybit BTCUSDT trade/book clock alignment

Date: 2026-12-29  
Base: Cycle 39 verified the one-day BTCUSDT trades and OB200 archives, their compression integrity and basic message structure.

## Why this step

Bybit's official public order-book documentation states that linear/inverse Level 200 data is pushed every 100 ms and that `cts` is the matching-engine timestamp correlated with `T` from the public trade channel. The order-book message also has `ts`, the system-generated message time. Cycle 39 confirmed that both trade and book archives are individually ordered, but did not yet measure how trades sit relative to the preceding book state under each clock.

Official reference: https://bybit-exchange.github.io/docs/v5/websocket/public/orderbook

## Isolated audit

- Re-download only BTCUSDT trades and the BTCUSDT linear OB200 book for 2026-12-20 UTC.
- Recheck compressed SHA-256, Content-Length, GZIP CRC and ZIP CRC.
- Record `ts` and `cts` first/last values and monotonicity.
- Distinguish snapshot depth from delta payload length; report the snapshot bid/ask lengths separately from maximum delta entries.
- For each valid trade, locate the latest preceding order-book message under both `ts` and `cts`.
- Report coverage before the first book message and p50/p95/p99/mean/max preceding-message age for each clock.
- Preserve the raw RPI column values without interpreting numeric semantics.

## Interpretation limits

A preceding-message age distribution is a clock-alignment diagnostic, not proof of executable fills or a trading edge. It does not reconstruct the full book, model network latency, or simulate queue priority. Snapshot/delta replay and final-snapshot reconciliation remain separate gates.

## Verification

Require Python 3.10–3.14, Windows synthetic tests, exact archive integrity checks, and an inspectable JSON artifact. If either clock is non-monotonic or either archive is incomplete, preserve `REVIEW_REQUIRED` and do not proceed to feature calculation.

PAPER/historical only. No live trading, paid services, new dependencies, secrets, or local Lenovo changes. Draft only; no merge to `main`.
