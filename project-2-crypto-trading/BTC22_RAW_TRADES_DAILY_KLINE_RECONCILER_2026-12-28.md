# BTCUSDT 2026-12-22 raw trades ↔ daily Kline reconciliation

Date: 2026-12-28 (Europe/Zagreb)  
Branch: research/project2-btc22-raw-kline-reconcile-2026-12-28  
Draft PR: #47  
Status: parser and synthetic regression suite implemented; real archive reconciliation NOT YET RUN.

## Why this step exists

The BTCUSDT 2026-12-22 raw-trades candidate was separately downloaded and validated by Bridge task 20261228050900000000000000000000:
- 7,618,201 rows;
- SHA-256 matched the official sidecar;
- ZIP CRC, six-column schema, positive finite numeric values, UTC-day membership and strictly increasing trade IDs passed;
- first/last IDs: 8563388436–8571007437;
- first/last timestamps: 2026-12-22T00:00:00.001Z–2026-12-22T23:59:59.943Z.

That validation did not compare the raw-trade content with the daily Kline totals. This new tool provides that separate evidence gate.

## What the reconciler does

reconcile_raw_trades_daily_kline.py is read-only for source archives and streams the raw-trades CSV from its ZIP. It:
1. verifies SHA-256 for the raw-trades and Kline ZIPs against their respective .CHECKSUM sidecars;
2. tests ZIP CRC and requires one data member per archive;
3. validates the raw-trades header id,price,qty,quote_qty,time,is_buyer_maker;
4. requires strictly increasing trade IDs, nondecreasing millisecond timestamps and all trades within the requested UTC day;
5. validates positive finite price, quantity and quote quantity, plus a true/false maker flag;
6. accumulates base and quote totals with Decimal;
7. treats is_buyer_maker=false as buyer-aggressor/taker-buy volume and accumulates its base/quote totals;
8. validates the single daily Kline row and compares base volume, quote volume, taker-buy base/quote volume and trade count;
9. writes a JSON report only to a new output path; an existing output path is rejected.

It does not require trade IDs to be contiguous, infer missing IDs from range width, modify inputs, or adjust discrepancies.

## Synthetic test evidence

Eight regression tests cover:
- exact raw-trades/Kline match;
- base-volume discrepancy;
- trade-count discrepancy;
- checksum mismatch;
- non-increasing trade IDs;
- non-monotonic timestamps;
- trade outside the UTC day;
- invalid maker flag.

GitHub Actions run 52235345843 completed successfully:
- Python 3.10: compile + 8/8 tests PASS;
- Python 3.11: compile + 8/8 tests PASS;
- Python 3.12: compile + 8/8 tests PASS;
- Python 3.13: compile + 8/8 tests PASS;
- Python 3.14: compile + 8/8 tests PASS.

## Real-data execution gate

The actual BTC22 candidate has not yet been run through this reconciler. The local archive paths are intentionally not guessed. When the local Bridge host is available, locate the already verified candidate and matching daily Kline ZIP/checksum, then run:

```powershell
python .\reconcile_raw_trades_daily_kline.py --date 2026-12-22 --raw-zip <verified-BTCUSDT-trades-2026-12-22.zip> --raw-checksum <matching-raw-trades.CHECKSUM> --kline-zip <verified-BTCUSDT-1d-2026-12-22.zip> --kline-checksum <matching-kline.CHECKSUM> --output <new-BTC22-raw-vs-kline-report.json>
```

Use a new report filename. Do not overwrite any archive, checksum, previous validation report or candidate evidence.

Interpretation:
- VOLUME_RECONCILED: all four Decimal volume totals and trade count match exactly for this date.
- REVIEW_REQUIRED: one or more totals differ; preserve the report and investigate. Do not scale, interpolate or silently correct.
- Any checksum/schema/CRC/UTC/ID/timestamp failure: reject the run as invalid input, do not interpret a volume result.

Even an exact daily match would not by itself prove minute-level aggTrades alignment, strategy validity, profitability or permission to use live funds. Project 2 remains PAPER-only.

## Files

- reconcile_raw_trades_daily_kline.py
- test_reconcile_raw_trades_daily_kline.py
- .github/workflows/project2-btc22-raw-kline-reconcile-tests.yml

Draft PR #47 remains isolated from main; no merge is requested.
