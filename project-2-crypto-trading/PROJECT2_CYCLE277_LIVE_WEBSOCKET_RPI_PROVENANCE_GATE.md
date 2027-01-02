# Project 2 — cycle 277: gate prospective Bybit WebSocket capture on RPI provenance

## Purpose

Record a separate prospective-feed feasibility check after cycle 276. This is not a historical backfill and does not change the cycle-272 preregistration. It asks whether a future public Bybit Linear WebSocket capture could preserve the same event-ordering, exact-value, depth, and RPI requirements before any capture is authorized.

## Official feed contract reviewed

### Public trade WebSocket

The official public trade channel documents:
- trade price and size as strings;
- taker side and exchange trade time;
- a cross-sequence `seq`;
- an `RPI` boolean explicitly marked **Deprecated**.

The documentation also warns that Futures and Spot messages may contain up to 1,024 trades and that multiple messages may be sent for the same `seq`. A collector must therefore preserve every trade and raw message boundary; it must not treat `seq` as a unique trade identifier or discard same-sequence messages.

### Public order-book WebSocket

The official Linear order-book channel offers Level 200 updates at 100 ms, snapshot/delta semantics, exact string price/size values, and an integer cross-sequence. This is structurally compatible with the study's depth and cross-sequence needs, subject to a prospective sample audit of actual BTCUSDT and SOLUSDT coverage and message integrity.

## Feasibility decision

**The public WebSocket pair is not yet approved for a prospective study under the existing contract.**

The trade stream has useful sequence and exact-value fields, and the book stream offers the required 200-level depth. However, the only documented RPI provenance field in the public trade message is marked deprecated. That does not establish a dependable, non-deprecated RPI classification contract for separating RPI=0 aggressive flow from RPI=1 prints.

Do not silently treat a deprecated field as guaranteed, infer RPI status from trade IDs/timestamps/side, or remove the RPI separation requirement. First establish a current authoritative non-deprecated RPI provenance mechanism and validate it with a bounded schema/sample review. If none exists, the current signed-flow feature remains infeasible under its preregistered definition.

## Prospective capture gate (not authorization)

Before any future live capture:
1. establish an authoritative, non-deprecated RPI provenance field or formally preregister a distinct research question that does not claim RPI-separated signed flow;
2. verify BTCUSDT and SOLUSDT public Linear trade and Level-200 book subscriptions;
3. preserve raw frames, receive order, exchange timestamps, all `seq` values, snapshot resets, and multiple trade messages sharing a `seq`;
4. audit exact decimal strings, sequence monotonicity/overlap semantics, reconnect gaps, and book reconstruction on a bounded sample;
5. define the prospective observation window, retention, integrity hashes, and failure handling before collection.

A prospective live capture cannot backfill the pinned 2026-12-26 through 2026-12-29 historical training dates or unlock the 2026-12-30 holdout. The 2026-12-31 data-quality-only boundary remains unchanged.

## Scope and safety

Documentation-only public-schema review. No WebSocket connection, live market-data capture, archive download, feature calculation, markout, holdout access, strategy change, live trading, credentials, paid data, new dependencies, or local runtime changes. Project 2 remains PAPER-only. No merge to `main`.

Stacked directly on Project 2 cycle 276 (#863).

## Primary references

- Bybit public trade WebSocket: https://bybit-exchange.github.io/docs/v5/websocket/public/trade
- Bybit public order-book WebSocket: https://bybit-exchange.github.io/docs/v5/websocket/public/orderbook
