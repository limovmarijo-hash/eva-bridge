# Project 2 — seven-day real USD-M archive reconciliation (cycle 8)

## Scope
Extend the verified four-day BTCUSDT/SOLUSDT raw-trades versus daily Kline reconciliation to seven consecutive UTC days: 2026-12-16 through 2026-12-22.

## Method
- Download daily raw-trades and 1d Kline ZIP archives for BTCUSDT and SOLUSDT.
- Download and verify each published SHA-256 sidecar before parsing (28 ZIPs and 28 sidecars).
- Run the existing Decimal-based reconciler independently for each of the 14 symbol/day combinations.
- Record status, raw/Kline trade counts, exact base/quote volumes and differences.
- Preserve REVIEW_REQUIRED as a distinct auditable outcome; it is not treated as exact reconciliation.

## Boundaries
Public read-only Binance Vision archives on ephemeral GitHub Actions runners only. No exchange credentials, account access, orders, funds, production strategy changes, paid services, new dependencies or local Lenovo file changes. Project 2 remains historical/PAPER-only. This data-integrity exercise is not evidence of strategy profitability.

## Verification
- Tested code/workflow head: `e94ffb8cb478dca826b2f376194907fa585b6fa2`.
- GitHub Actions push run [52425939333](https://github.com/limovmarijo-hash/eva-bridge/actions/runs/52425939333): **SUCCESS, 7/7 jobs** — real archive reconciliation, Python 3.10–3.14 and Windows path guard.
- Final PR head: `8c521764598b93998330d3f3473852c8ba566282`. Independent commit comparison confirms the only commit after the tested code/workflow head adds this cycle record; no executable code or workflow changes.
- All **28 SHA-256 sidecars** (14 raw-trades ZIPs and 14 Kline ZIPs) verified **OK** before parsing.
- All **14 symbol/day reports** returned `VOLUME_RECONCILED`: BTCUSDT and SOLUSDT for every UTC date 2026-12-16 through 2026-12-22.
- For every pair, raw-trade and Kline trade counts matched exactly; base-volume, quote-volume and trade-count differences were all zero. No pair returned `REVIEW_REQUIRED`.
- Verification of executable changes and the preceding documentation-inclusive head `d4534a2870fc28d6d5ca91e6e3dd93efeba9ceca`: GitHub Actions PR run [52427353427](https://github.com/limovmarijo-hash/eva-bridge/actions/runs/52427353427) **SUCCESS, 7/7 jobs**. The latest follow-up commit only corrects this evidence note; it does not change executable code or workflow.
- These results establish archive/data reconciliation only, not trading performance, profitability or a strategy edge.

