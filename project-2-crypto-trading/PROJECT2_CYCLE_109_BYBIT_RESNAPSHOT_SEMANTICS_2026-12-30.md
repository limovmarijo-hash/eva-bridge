# Project 2 — cycle 109: Bybit snapshot replacement semantics and audit boundary

## Finding

The seven-day price/book audit in cycle 108 surfaced a non-`u=1` snapshot on 2026-12-17: the preceding applied delta has update ID `1763661`, while the snapshot has update ID `1763700`. The current evaluator records 38 skipped update IDs, compares the new snapshot against the previously replayed book, and leaves the strict multi-day result at `REVIEW_REQUIRED`.

The official Bybit V5 public order-book documentation says that **every newly received `snapshot` replaces/resets the local order book**. It also says Bybit may resend a snapshot when it detects a problem and that the resent snapshot contains the latest data. The `u=1` value is separately described as the service-restart case; it is not the only snapshot-replacement case.

Source: https://bybit-exchange.github.io/docs/v5/websocket/public/orderbook

## Interpretation

The current non-`u=1` snapshot comparison can classify a legitimate authoritative replacement as a replay mismatch. The current skipped-ID counter also treats the difference between the preceding delta and a replacement snapshot as if it necessarily represented missing archived deltas. The official stream contract does not support that inference for a snapshot.

This does **not** prove that the 2026-12-17 archive is complete, nor does it establish that trades before the replacement snapshot had a reliable preceding book. A replacement snapshot only establishes the book from its own `cts` onward. Trades between the last previously applied delta and the replacement snapshot may have been compared against stale state if updates were omitted before the snapshot arrived.

## Required next implementation, not performed in this cycle

1. Treat every valid `snapshot` as an authoritative replacement of bids and asks, regardless of its `u` value; do not compare it against the previous epoch/book as though it were a delta continuation.
2. Keep the explicit `u=1` restart counter as a distinct diagnostic, but do not use it as the sole snapshot-reset predicate.
3. Replace the misleading non-reset-snapshot gap interpretation with explicit replacement-boundary diagnostics. Do not infer missing archive messages from snapshot update-ID differences alone.
4. Preserve a fail-closed audit boundary for trades in any interval whose preceding book is uncertain. At minimum, identify trades after the last known applied event and before the replacement snapshot; do not silently count stale-book comparisons as verified.
5. Add offline regressions for a non-`u=1` replacement whose contents differ from the prior replay, a replacement with an update-ID jump, trades before/during/after the replacement boundary, and a subsequent delta/snapshot sequence.
6. Re-run the exact seven-day audit and keep `REVIEW_REQUIRED` unless every daily evidence gate is independently satisfied.

## Safety and scope

Research/documentation only. No evaluator, strategy, thresholds, fills, fees, slippage, trade classification, or live-trading behavior changed. No live trading, accounts, orders, funds, credentials, secrets, paid services, new dependencies, or local Lenovo/EVA runtime changes. No profitability claim. Draft/unmerged; stacked on Project 2 cycle 108, not `main`.
