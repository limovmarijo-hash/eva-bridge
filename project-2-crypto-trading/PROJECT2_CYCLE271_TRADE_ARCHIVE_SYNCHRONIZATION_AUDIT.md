# Project 2 — cycle 271: Bybit Linear public trade archive synchronization audit

## Purpose

Cycle 269 closed the fixed L2-only book-pressure training diagnostic as no-go: none of its 36 cells cleared the unchanged 24 bp hurdle. The next pre-agreed research direction is full-depth order-flow imbalance, aggressive-flow absorption/withdrawal and adverse-selection markouts. Before calculating any such feature, establish that the matching Bybit public trade archives are available, structurally valid, and temporally usable alongside the already pinned order-book archives.

This cycle is strictly a **data-source feasibility and integrity audit**. It does not calculate signals, choose thresholds, estimate profitability, simulate fills or promote a strategy.

## Fixed source scope

- Symbols: BTCUSDT and SOLUSDT, Bybit Linear only.
- Training dates only: 2026-12-26 through 2026-12-29 UTC.
- Public archive layout: `https://public.bybit.com/trading/{SYMBOL}/{SYMBOL}{YYYY-MM-DD}.csv.gz`.
- Eight expected trade archives, one per symbol/date, matching the eight already pinned cycle-255 order-book training archives.
- Public directory listings expose all eight corresponding BTCUSDT and SOLUSDT daily files. Actual archive bytes, schema, compressed checksums and row-level time coverage are not considered verified until this cycle's exact-head CI finishes.
- The Bybit Linear CSV schema includes the trailing `RPI` flag in these recent archives; the audit requires it and reports aggregate RPI/non-RPI counts.
- The 2026-12-30 candidate holdout remains locked. The 2026-12-31 archive remains data-quality-only and is not accessed.

## Audit contract

The streaming auditor:

1. Constructs URLs only from the fixed symbol/date allowlist.
2. Downloads each compressed archive with a strict 250 MB compressed-size ceiling and computes SHA-256 over the exact compressed bytes.
3. Streams the gzip CSV to EOF, thereby checking gzip integrity, without retaining trade rows or writing raw data to the repository.
4. Requires the exact public trade CSV header, including the trailing `RPI` field, and validates symbol, taker side, positive Decimal price/size, nonempty trade-match ID and timestamp inside the UTC day.
5. Requires the `RPI` flag to be the documented binary representation `0` or `1`, then reports only aggregate counts for both values.
6. Parses timestamps directly as `Decimal` seconds; binary floating-point conversion is prohibited.
7. Reports row count, Buy/Sell taker counts, RPI/non-RPI counts, minimum/maximum timestamp, timestamp fractional precision, and adjacent increasing/decreasing/equal timestamp counts. It measures source order rather than assuming chronological order.
8. Emits only aggregate archive metadata, byte size and SHA-256. No raw trade rows, prices, sizes, account data or credentials are uploaded.

Synthetic tests cover exact allowlists, Decimal timestamp precision, same-time trades, newest-first ordering, RPI flag counts and invalid values, malformed headers, symbol/side/price errors, date-boundary rejection, gzip streaming and compressed-byte SHA-256.

## Synchronization and interpretation limits

The existing L2 archive is a 200-level snapshot/delta stream with matching-engine timestamps in milliseconds. The public trade CSV exposes a decimal-seconds timestamp and trade-match ID, but the CSV does not provide the public V5 cross-sequence field. Therefore this cycle does **not** claim a deterministic event-by-event merge between trades and book deltas. Any later study must preserve timestamp precision, quantify equal-time and ordering ambiguity, use explicitly defined time buckets/causal lags, and reject lookahead.

The public V5 trade schema documents taker side, price, size, millisecond time and a cross-sequence field; this is useful context but does not add that sequence field to the historical CSV. Do not silently substitute live API data or infer unavailable fields.

Only after all eight archives pass integrity and schema checks may a subsequent preregistered cycle evaluate signed aggressor notional, full-depth OFI, depth depletion/replenishment and causal post-event markouts. Passive-maker queue/fill modelling remains a separate experiment: displayed market-by-price depth cannot be represented as observed queue position or guaranteed fills.

## Safety and verification

Historical/PAPER only. No live orders, account endpoints, credentials, paid data, new dependencies, strategy tuning or local runtime changes. The unchanged 24 bp round-trip fee-plus-assumed-slippage hurdle remains in force for later economic diagnostics. No holdout access and no main-branch merge.

Draft/unmerged; stacked directly on Project 2 cycle 270 (#847). Do not mark the audit complete until all eleven exact-head CI jobs pass and the eight aggregate archive reports are independently reviewed.
