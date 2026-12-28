# Binance USD-M aggTrades — 2026-12-22 validation
Date recorded: 2026-12-28  
Symbols: BTCUSDT, SOLUSDT  
Retry structural validation task: fee4dc301103339601e62de8c49125f2  
Retry directory: %LOCALAPPDATA%\EVA\Project2-Data-Staging\2026-12-22-retry\aggTrades

## Acquisition recovery

The first two-symbol download task 0235d56fc57441936b4ee1479d5d142a timed out after 180 seconds. Read-only inspection found:
- BTCUSDT archive: published SHA-256 matched and ZIP CRC passed; reused without downloading again.
- SOLUSDT archive: partial, SHA-256 mismatch and invalid ZIP; rejected and left untouched.

Retry task 8dde8b8fe1f830eb1ab812bad1a3a3f1 copied the validated BTC archive and its checksum into a separate retry directory, downloaded only SOLUSDT again, and passed the published SHA-256 check. The original invalid SOL file remains isolated and unused.

## Structural validation

The reusable one-day validator completed with overall STRUCTURE_PASS. Both archives passed SHA-256, ZIP CRC, exact seven-column schema, aggTrade-ID continuity, timestamp monotonicity, UTC-day bounds and per-row checks. Zero invalid rows.

| Symbol | ZIP bytes | SHA-256 | CSV rows | Underlying ID gaps between ranges | Overlaps |
|---|---:|---|---:|---:|---:|
| BTCUSDT | 35,897,349 | 7a712b294c85e78397cb0d7c083b92a6f2bd2f7ef565f27c88b41dbf2b9bbb26 | 2,981,395 | 591 | 0 |
| SOLUSDT | 3,894,873 | f8b176a9811364b2db575e852eed7475db0d977f29886ae8f6fe6bbf9a733508 | 264,281 | 132 | 0 |

## Descriptive flow totals

| Symbol | Buyer-aggressor base qty | Seller-aggressor base qty | Total base qty |
|---|---:|---:|---:|
| BTCUSDT | 170,593.853 | 163,970.408 | 334,564.261 |
| SOLUSDT | 11,978,843.99 | 11,955,250.22 | 23,934,094.21 |

These totals are descriptive only. The daily Kline reconciliation is a separate gate and must be completed before labeling either symbol volume-reconciled. The guarded rerun completed; the mixed per-symbol result is recorded below.

## Gate execution note

Initial Bridge task 69bb3522d28b0c4ba4e1c70e0cdd5d73 ran before the structural report had been written and failed with FileNotFoundError; this was a sequencing error, not a market-data validation failure. Guarded rerun f4699d619ae1972050fcdde0322f6a40 completed successfully and produced the mixed per-symbol result below.


## Daily Kline cross-check — mixed result

The guarded rerun completed successfully in Bridge task f4699d619ae1972050fcdde0322f6a40 after the aggTrades structural report existed.

- SOLUSDT: all four daily volume measures match exactly; status VOLUME_RECONCILED.
- BTCUSDT: daily Kline minus aggTrades is -3.275 BTC and -157,326.025 USDT quote; taker-buy base/quote differences are the same amounts. Kline trade count is 7,618,201 versus underlying ID-range width sum 7,618,431 (difference -230). Status KLINE_REVIEW_REQUIRED.

Both archives are structurally valid. Do not modify quantities to force agreement. As with 2026-12-23 BTC, the cause is unresolved; official USD-M documentation notes insurance-fund/ADL exclusions and RPI aggregation without a distinct tag in the aggregate-trade response. These are possible source-scope factors, not a proven explanation for the exact discrepancy.

Final per-symbol status for 2026-12-22: BTCUSDT STRUCTURE_PASS / KLINE_REVIEW_REQUIRED; SOLUSDT STRUCTURE_PASS / VOLUME_RECONCILED.
