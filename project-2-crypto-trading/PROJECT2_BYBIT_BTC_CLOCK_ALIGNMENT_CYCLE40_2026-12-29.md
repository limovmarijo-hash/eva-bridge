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


## Exact-head results — 2026-12-29

- Verified code head: `f5194c19fe45d5b12e335e537bc0eae5832a6df1`.
- Workflow run `52606254172`: all seven jobs passed — Python 3.10–3.14, Windows, and full trade/book clock audit.
- Overall status: `ARCHIVE_CLOCK_AUDIT_OK`.
- Artifact `18180408996`, SHA-256 `0d919736e002227256d7f55e7b413f8fecb9865ebf92c387aa503b780c55e8e5`.
- The same compressed archive hashes as cycle 39 were independently reproduced; GZIP and ZIP CRC checks passed.

### Snapshot versus delta payload

Both recorded snapshots contain exactly 200 bid entries and 200 ask entries. Delta payloads reached 400 bid and 400 ask entries in a single message; those are changed-price entries, not the snapshot depth. The earlier 400-entry observation therefore does not contradict the OB200 snapshot depth.

### Both order-book clocks

- `ts`: first `1797724801283`, last `1797811201283` ms; 0 regressions.
- `cts`: first `1797724801181`, last `1797811201182` ms; 0 regressions.
- Update-ID and cross-sequence regressions: 0; snapshots 2; deltas 863,236.

### Preceding-message age for BTC trades

There were 2,633,511 valid trades. For both clocks, 2,633,433 trades had a preceding book message; 78 trades occurred before the first archived book message.

| Metric | Matching-engine `cts` | System `ts` |
|---|---:|---:|
| Mean age | 49.269 ms | 49.576 ms |
| p50 | 49 ms | 49 ms |
| p95 | 94 ms | 95 ms |
| p99 | 98 ms | 99 ms |
| Maximum | 224 ms | 222 ms |

The two clocks produce very similar preceding-message ages. `cts` is marginally lower on mean/p95/p99, while `ts` has a 2 ms lower maximum. This does not establish a decisive statistical advantage by itself. Bybit's official documentation identifies `cts` as the matching-engine timestamp correlated with public-trade `T`; use `cts` as the primary event-time clock in the next replay gate, while retaining `ts` for diagnostics.

## Next gate

Implement snapshot/delta reconstruction, apply each delta with the documented zero-size deletion rule, and compare the rebuilt book with the next full snapshot. Only after that passes should price/side matching of each trade against the immediately preceding book be measured. No fills, queue priority, latency simulation or profitability claims are made here.
