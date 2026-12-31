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


## Exact-head verification — 2026-12-29

- PR code head: `d1bcc5521a973ae3b578c94f55a88b39412e4994`.
- Workflow run `52605157977`: all seven jobs passed — Python 3.10–3.14, Windows, and live public archive availability probe.
- Four public archive URLs returned HTTP 200 using HEAD; no fallback Range GET was needed:
  - BTCUSDT trades: 91,360,388 bytes.
  - BTCUSDT linear OB200 order book: 192,769,342 bytes.
  - SOLUSDT trades: 13,970,657 bytes.
  - SOLUSDT linear OB200 order book: 44,595,256 bytes.
- Total advertised compressed size: 342,695,643 bytes (approximately 326.9 MiB).
- Artifact `18179609772`, name `bybit-archive-availability-cycle38`, SHA-256 `342478f5d29f4db034890f4f7b2163f3320b97c4daf2284b6198a7b8cd0cb8ef`.
- Report status `AVAILABLE`, 4/4 targets available, `downloaded_archive_bytes=0`.

This confirms endpoint availability only. It does not validate archive checksums, CSV/JSON schemas, book sequence continuity, trade/book timestamp alignment, or market performance. The next step is a bounded one-day BTCUSDT download and streaming integrity/schema audit before expanding to SOLUSDT.
