# Project 2 — cycle 280: distinguish OKX 5000-level history from RPI-aware book data

## Purpose

Close a specific omission in the cycle-279 OKX candidate assessment: the official historical-data endpoint now documents both module 4 (400-level order book) and module 5 (5000-level order book, available from 2025-11-01). Determine whether module 5 can satisfy the existing depth requirement without incorrectly assuming it preserves RPI provenance.

This is a documentation-only schema gate. It does not authorize archive downloads, market-data capture, calculations, replay, strategy changes, or a change to the preregistration.

## Official documentation findings

1. The public historical-market-data endpoint is `GET /api/v5/public/market-data-history`. It returns archive metadata and downloadable file URLs. The documentation identifies module 1 as tick-by-tick trades, module 4 as 400-level order book, and module 5 as 5000-level order book from 2025-11-01.
2. The endpoint accepts `instType=SWAP`, `instFamilyList`, daily date aggregation, and inclusive millisecond begin/end timestamps. The documented example uses `BTC-USDT` as an instrument family.
3. OKX explicitly says historical backfill is still in progress and availability varies by module, instrument and time period. Trade archives are typically T+2 and order-book archives typically T+3.
4. The documentation's historical endpoint section describes module numbers, file listing metadata and availability; it does not publish a module-5 archive column schema or state that module-5 files preserve the RPI-aware fields of the live `books-rpi` channel.
5. The live public `books-rpi` channel is a distinct documented feed: 400 levels, with each price level represented as `[price, totalQty, nonRpiQty, count]`, and sequence continuity represented by `seqId` / `prevSeqId`. Its RPI quantity is `totalQty - nonRpiQty`. The existence of module 5 does not prove that the historical 5000-level archive has these same fields or RPI semantics.
6. The public aggregated `trades` channel documents exact-string `px` / `sz`, taker `side`, `source`, `count`, and `seqId`; multiple trade updates may share a `seqId`. The historical module-1 archive documentation does not guarantee that all of these fields, especially `source` and `seqId`, survive in the files.

## Decision

**Add module 5 to the candidate inventory, but do not approve OKX historical data.**

Module 5 is a potentially useful depth candidate because its documented 5000-level depth exceeds the preregistered 200-level requirement. It is not yet a valid replacement for the RPI-aware book input: the official public documentation does not establish that the historical files preserve RPI quantities or a sequence field that can be joined to module-1 trades. Module 4 has the same unresolved historical RPI/schema question and is not presumed equivalent to the live `books-rpi` channel either.

No claim is made that target-date files exist for BTC-USDT-SWAP or SOL-USDT-SWAP. No archive metadata request was successfully executed in this cycle, and no archive file was downloaded or inspected.

## Next admissible gate

1. Query only the public module-listing endpoint for modules 1 and 5, `instType=SWAP`, families BTC-USDT and SOL-USDT, and the already approved training dates 2026-12-26 through 2026-12-29. Record exact returned filenames, dates, file sizes and missing cells; do not infer availability from the website's broad date range.
2. Before any archive file is downloaded, require a separate bounded-sample decision. If later authorized, inspect only a small, representative sample from the exact returned files and record the original headers and raw field types. No archive contents are inspected in this cycle.
3. Reject the candidate if module-1 trades do not preserve exact decimal values, taker side, RPI source provenance and sequence identity, or if module-5 order-book records do not preserve exact decimals, 5000-level depth, RPI-aware total/non-RPI quantities and sequence continuity.
4. Do not equate trade `seqId` with a unique trade key. Validate repeated sequence IDs, snapshots, empty updates, sequence resets and cross-channel ordering before any causal join.
5. Keep the 2026-12-30 holdout locked and 2026-12-31 data-quality-only. No calculations, markouts, backtests, live capture or strategy changes until every source gate is independently passed and a separate decision authorizes them.

## Boundaries

- Free/public market data only; no paid services, account endpoints, trading credentials or live orders.
- No new dependencies or local runtime changes.
- No archive downloads or market-data capture in this cycle.
- Do not weaken the existing signed-flow / 200-level OFI preregistration.
- Draft/unmerged; stacked directly on Project 2 cycle 279 (#869). No merge to main.

## Official sources

- OKX V5 API — Get historical market data: https://www.okx.com/docs-v5/en/#public-data-rest-api-get-historical-market-data
- OKX V5 API — public trades and order-book channels: https://my.okx.com/docs-v5/en/
- OKX V5 API changelog — module 5 and RPI naming: https://my.okx.com/docs-v5/log_en/
- OKX historical market-data overview: https://www.okx.com/historical-data
