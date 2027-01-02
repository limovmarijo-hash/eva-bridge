# Project 2 — cycle 279: assess OKX public RPI trade/book source feasibility

## Question

After cycle 278 rejected Bybit SBE as a current source, assess whether OKX public market data could satisfy the existing signed-flow research contract without weakening its RPI provenance, cross-sequence, exact-decimal, 200-level depth, BTC/SOL coverage, and free/public access requirements.

This is a documentation-only candidate gate. It does not authorize capture, archive download, calculations, strategy changes, or a change to the preregistration.

## Official-schema findings

### Public trade channel

The OKX V5 public WebSocket `trades` channel is available on `/ws/v5/public`. Its documented message includes:

- `tradeId`, exact-string `px` and `sz`, taker `side`, and millisecond `ts`;
- `source`, distinguishing ordinary and RPI-origin trades (the current REST documentation describes `0` as normal and `1` as RPI);
- `count`, because one message can aggregate multiple matches; and
- `seqId`, a market-data sequence identifier.

The channel aggregates by taker order, filled price and source. The documentation says the trade ID is the last ID in an aggregate, and `count` gives the number of matches. Different trade updates can share the same `seqId`; it must therefore not be treated as a unique trade key.

The API reference's older wording calls source `1` an Enhanced Liquidity Program (ELP) order. OKX's 2026-07-28 changelog renamed ELP to RPI and its 2026-11-05 changelog states that ELP names were retired after 2026-10-31. The source value's current wire semantics and historical-file representation still require direct schema confirmation; do not infer them solely from the old label.

### RPI order book

The public `books-rpi` channel provides a 400-level full snapshot and incremental updates every 100 ms. Each level contains `[price, totalQty, nonRpiQty, count]`; tradeable RPI quantity is `totalQty - nonRpiQty`. The channel uses `seqId` / `prevSeqId` for continuity and does not provide a usable checksum. The documented `books-rpi` view contains visible, currently tradeable RPI depth; hidden RPI liquidity is not represented in this consolidated view.

The public `books-rpi` channel does not carry the VIP4 restriction documented for the separate 400-level `books-l2-tbt` channel. The candidate must use `books-rpi`, not assume `books-l2-tbt` is freely accessible.

### Cross-stream sequence

The OKX documentation states that order-book and aggregated-trade data are published sequentially. Both the `trades` message and `books-rpi` message expose `seqId`, and each instrument has its own sequence-ID set.

This is promising, but the documentation does not explicitly define a complete, lossless cross-channel event ledger or explain every case where multiple trade messages share a sequence ID relative to book updates. Therefore, a common sequence space is a strong candidate hypothesis, not yet a proven historical event-order contract. It must be validated from a bounded, independently inspected public sample before it is relied on for causal joins.

### Historical archive availability

OKX's public historical-market-data endpoint documents:
- module `1`: tick-by-tick trade history;
- module `4`: 400-level order-book history;
- SWAP as a supported instrument type;
- daily files, with most trade files typically available T+2 and order-book files T+3.

OKX explicitly warns that historical backfill is in progress and availability varies by module, instrument and time period. The documentation does not establish that module 1 files retain the live WebSocket `source` and `seqId` fields, nor that module 4 files preserve RPI quantities and sequence IDs in a directly joinable form. No claim is made that the target BTC/SOL archives are currently present.

## Decision

**Keep OKX as a promising candidate; do not approve it as a valid research source yet.**

It is materially more promising than the rejected Bybit SBE route because the public API documents RPI-source trade messages, a public 400-level RPI book, and sequence identifiers on both trade and book messages. However, the essential historical-file schema and cross-channel sequence contract remain unverified.

## Required gates before any capture or market calculation

1. Inspect the official module 1 and module 4 file schemas for `BTC-USDT-SWAP` and `SOL-USDT-SWAP`. Confirm exact decimal strings, taker side, RPI source provenance, sequence fields, timestamps, and instrument identity.
2. Check exact archive availability for the already approved training dates 2026-12-26 through 2026-12-29. Treat a missing module, date, symbol, or field as a hard failure; do not substitute another venue or infer missing sequence values.
3. Prove from official semantics and a separately authorized bounded sample that trade and book `seqId` values share a usable per-instrument ordering contract, including repeated trade sequence IDs, snapshots, empty updates, sequence resets, and reconnect gaps.
4. Verify the 400-level historical book is RPI-aware and that RPI trade and book quantities can be reconciled without double counting.
5. Only after all gates pass may a separate decision consider a bounded public-data capture or historical replay. No capture is authorized by this document.

## Preserved boundaries

- Candidate holdout 2026-12-30 remains locked and untouched.
- 2026-12-31 remains data-quality-only.
- Historical/PAPER only; no live orders, account endpoints, or trading credentials.
- No archive downloads, market-data capture, calculations, markouts, backtests, strategy changes, paid services, new dependencies, or local runtime changes in this cycle.
- Do not weaken the existing preregistration or claim a validated edge.
- Documentation-only; draft/unmerged; stacked directly on Project 2 cycle 278 (#867). No merge to main.

## Official sources reviewed

- OKX V5 API — public trades and order-book WebSocket channels: https://my.okx.com/docs-v5/en/
- OKX V5 API — RPI order book and `books-rpi` schema: https://my.okx.com/docs-v5/en/
- OKX V5 API — historical market data modules and availability caveats: https://my.okx.com/docs-v5/en/
- OKX changelog — ELP to RPI renaming and retirement of ELP names: https://app.okx.com/docs-v5/log_en/
- OKX historical market-data overview: https://www.okx.com/historical-data

Documentation-only source-feasibility gate. No code CI is applicable to this cycle.
