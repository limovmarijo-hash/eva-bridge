# Project 2 — BTC22 archive identity guard

Date: 2026-12-28 (Europe/Zagreb)
Starting point: PR #97, head `5f65826c5e099e67bc58f613f927c24e3bd8b7ea`
Working branch: `research/project2-btc22-archive-identity-guard-2026-12-28`

## 1. Independent finding

The existing raw-trades/Kline reconciler verifies checksums, ZIP CRC, CSV schema, UTC-day bounds and exact aggregate equality. However, the supplied archive filenames and their sole ZIP member names were not bound to the requested date and instrument. A caller could accidentally provide a valid but wrong-symbol or wrong-day archive pair and receive a comparison that was structurally valid but not the intended BTCUSDT/SOLUSDT evidence.

This is especially important before the still-pending real BTC22 archive run. It does not imply that any previous market result is wrong.

## 2. Isolated correction

- Require raw archive names to match `{SYMBOL}-trades-{UTC_DAY}.zip`.
- Require Kline archive names to match `{SYMBOL}-1d-{UTC_DAY}.zip`.
- Require the sole CSV member name to match its archive identity exactly.
- Reject a raw/Kline symbol mismatch before parsing or aggregation.
- Add synthetic regressions for wrong symbol, wrong day and mismatched ZIP member.
- Preserve checksum, CRC, read-only input and exclusive output behavior.

## 3. Boundaries

- Stacked on Project 2 PR #97; no changes to `main`, no merge.
- Synthetic archives only; no real source archive or checksum sidecar was read or modified.
- PAPER-only. No strategy changes, live orders, real funds, exchange credentials, paid services or API subscriptions.
- This is an input-identity preflight, not evidence that the actual BTCUSDT 2026-12-22 archive has been reconciled.

## 4. Verification

- The first CI attempts exposed integration issues between strict ZIP member identity and lower-level parser tests, plus two fixtures that intentionally rebuilt Kline ZIPs with generic member names. The API was narrowed so strict identity binding is applied by the paired reconciler while standalone parser calls retain their prior behavior; fixtures now preserve the archive's expected member identity.
- Final code/test head: `6fe6a2d6c4245133e0377c7d10512b6ced904ee4`.
- Pull-request GitHub Actions run [52400593657](https://github.com/limovmarijo-hash/eva-bridge/actions/runs/52400593657): **SUCCESS, 6/6 jobs**. Matching push run [52400584701](https://github.com/limovmarijo-hash/eva-bridge/actions/runs/52400584701): **SUCCESS, 6/6 jobs**.
- Python 3.10–3.14: compile and all 20 synthetic regression tests passed on each version.
- Windows: all 20 report-path and archive reconciliation tests passed.
- Real archive reconciliation remains a separate local-staging evidence gate; these runs use synthetic ZIP archives only.

**Status:** Draft; exact-head code/test CI successful; no merge.
