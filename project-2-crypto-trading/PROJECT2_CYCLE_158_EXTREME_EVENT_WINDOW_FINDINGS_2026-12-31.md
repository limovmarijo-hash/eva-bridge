# Project 2 — cycle 158: findings from bounded event windows

## Evidence source

The cycle 157 exact-head workflow run `52945150146` completed the real public Bybit BTCUSDT archive clock audit for 2026-12-15 and 2026-12-17. Its seven-day artifact `bybit-btc-clock-alignment-extreme-days-cycle156` (artifact `18321092927`, SHA-256 `a339702373a37387d95c1ad5d84a65d968a344cc34634a4baacdd2ee60c907e9`) contained both event-context reports. The extracted reports were inspected; the temporary raw archive files were not retained.

Both reports returned `ARCHIVE_CLOCK_AUDIT_OK`. The two clocks identify the same maximum-age trade match on each day.

## 2026-12-15

- Target trade: `7b5ea401-9923-5fe1-b718-3625b898ff4e`, BTCUSDT Buy, price 44160.00, size 0.003, timestamp 1797321270468 ms.
- Last preceding book event: delta, `update_id=22476075`, `sequence=871600196119`; its timestamp was 11,873 ms earlier on transport `ts` and 11,875 ms earlier on exchange `cts`.
- First following book event: snapshot, `update_id=1`, `sequence=871600268832`; it appeared 20 ms after the trade on `ts` and 17 ms after on `cts`.
- Across the gap, the observed update ID changes from 22,476,075 to 1 while sequence increases by 72,713. The next message is explicitly a snapshot.

## 2026-12-17

- Target trade: `11725133-dbbd-512a-9f03-f8663e801487`, BTCUSDT Sell, price 45107.40, size 0.001, timestamp 1797497789029 ms.
- Last preceding book event: delta, `update_id=1763661`, `sequence=873621608987`; its timestamp was 3,646 ms earlier on `ts` and 3,648 ms earlier on `cts`.
- First following book event: snapshot, `update_id=1763700`, `sequence=873621634102`; it appeared 255 ms after the trade on `ts` and 251 ms after on `cts`.
- Across the gap, update ID increases by 39 and sequence by 25,115; the first observed following event is still a snapshot.

## Interpretation boundary

The event windows establish a long interval between the last captured preceding book event and the target trade, followed by a snapshot shortly afterward. On 2026-12-15 the snapshot also begins a new update-ID sequence; on 2026-12-17 the observed update ID continues numerically. These facts are consistent with distinct archive/feed-boundary patterns, but they do not prove a network outage, exchange-side reset, capture failure, or any other cause. A snapshot is not by itself proof of a feed restart. The bounded context omits full depth, intermediate events outside the retained five-message windows, connection telemetry, and exchange-side diagnostics.

The archive clock audit's green integrity/schema/chronology result does not imply a maximum book-freshness SLA. No freshness threshold or matching rule is proposed from these observations alone.

PAPER/research-only. Documentation only; no replay/matching logic, strategy, thresholds, fills, fees, slippage, live trading, exchange accounts, credentials, secrets, paid services, new dependencies or local Lenovo/EVA runtime changed. Draft/unmerged; stacked on Project 2 cycle 157, not `main`.
