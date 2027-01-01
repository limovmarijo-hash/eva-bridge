# Project 2 — Cycle 215: update-ID accounting across reset snapshots

Date: 2027-01-01

## Finding

Cycle 214 directly verifies skipped update-ID arithmetic across consecutive deltas. The replay parser also has a distinct restart path: a snapshot with update ID `u=1` resets the local order book after a service restart. That reset must not be misreported as a forward delta gap or an ordinary update-ID regression.

Bybit documents `u=1` as a service-restart snapshot that replaces the local order book: https://bybit-exchange.github.io/docs/v5/websocket/public/orderbook

## Regression

Synthetic sequence:
- initial snapshot at update ID 100;
- consecutive delta at 101;
- restart snapshot at update ID 1;
- first post-reset delta at update ID 2.

Expected evidence: one reset snapshot, zero update-ID regressions, zero gap events, zero skipped update IDs, and both deltas applied.

Historical/PAPER-only. No exchange archive, holdout data, strategy, fees, trading behavior, credentials, paid data, dependencies or local runtime are changed.

## Verification

Require exact-head compilation and the replay integrity regressions from cycles 209–215 on Python 3.10–3.14 and Windows.

Draft/unmerged; stacked on Project 2 cycle 214 (#697), not main. No merge to main.
