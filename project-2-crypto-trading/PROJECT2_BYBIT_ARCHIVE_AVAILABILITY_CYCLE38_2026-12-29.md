# Project 2 — cycle 38: Bybit public archive availability gate

Date: 2026-12-29  
Base: Project 2 cycle 37 daily raw-trades/Kline reconciliation, including the historical RPI schema clarification.

## Why this is the next step

Cycle 37 closed the selected Binance data-quality question: the five daily raw-trades/Kline pairs reconcile exactly, and the inspected aggTrades boundary transfers are attributable to 100 ms grouping and first-trade timestamp bucketing. The archive schema does not retain the RPI-excluded `nq` field, so historical RPI decomposition is not recoverable from those files.

The next useful Project 2 step is to check whether a second public venue can supply a real trade + order-book dataset for the already defined PAPER-only H1 research track. Bybit documents public archived historical trades; the published archive URL patterns also identify a daily linear order-book archive. The execution container's DNS previously failed for public market-data hosts, so use a bounded GitHub-hosted availability check before attempting any large data transfer.

## Scope

- Fixed sample date: 2026-12-20 UTC.
- Symbols: BTCUSDT and SOLUSDT.
- Probe public daily trade CSV.GZ and linear order-book OB200 ZIP URLs.
- Prefer HTTP HEAD; if unsupported, issue only a one-byte `Range: bytes=0-0` GET and close immediately.
- Record HTTP status, advertised size, Last-Modified, and whether range was honored.
- Download zero archive bytes by design; no credentials, account access, subscriptions, trading, or exchange writes.
- Preserve partial/unavailable outcomes as evidence rather than treating network errors as proof that an archive does not exist.

## Verification

Require Python 3.10–3.14, Windows unit tests, and an inspectable JSON artifact from the read-only public endpoint probe. The report's `downloaded_archive_bytes` must remain zero.

If the endpoints are available, the next isolated step is a bounded one-symbol archive integrity/format audit before any trade/book synchronization or H1 markout. If they are unavailable, record the exact HTTP/network result and do not fabricate or substitute data.

## Strategy boundary

PAPER/historical only. No live orders, funded activity, account keys, API secrets, paid data, new dependencies, or local Lenovo changes. No profitability claim. Draft only; no merge to `main`.
