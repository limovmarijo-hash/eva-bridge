# Binance USD-M aggTrades — extended sample 2026-12-24 to 2026-12-25
Date recorded: 2026-12-28  
Branch: research/project2-data-ingest-2026-12-28  
Status: all four archives passed checksum, ZIP CRC and structural validation. Daily-Kline reconciliation is pending.

## Acquisition and validation

Local Bridge task 5daf80e943c92f36694c3565af399702 completed with exit_code=0 and overall_status=STRUCTURE_PASS for BTCUSDT and SOLUSDT on both dates.

| UTC date | Symbol | ZIP bytes | SHA-256 | CSV rows | ZIP CRC / structure |
|---|---|---:|---|---:|---|
| 2026-12-24 | BTCUSDT | 30,975,847 | ba11d3918a29d4b545674d1d11658218e312a6df0d1ef62596924f37c09602bc | 2,550,642 | PASS |
| 2026-12-24 | SOLUSDT | 3,264,870 | 77cb122694a043577e5a32f82cfbeaec3e43ea11914e8ba769aef9083f59b7f8 | 220,571 | PASS |
| 2026-12-25 | BTCUSDT | 26,358,907 | 25330ce1f368f0efae193d3f99ce3508f5d22af1a4d0a47717647acf07950f94 | 2,169,105 | PASS |
| 2026-12-25 | SOLUSDT | 2,904,238 | 6850aa99784e40325d6086d9a508882a6f05cc3ee5e76e034eea3bb2415d7577 | 200,499 | PASS |

All four files have the expected seven-column aggTrades schema. For every symbol/date:
- no aggTrade-ID gaps or regressions;
- no timestamp regressions;
- all rows passed positive-price/quantity, valid range and boolean checks;
- first and last timestamps lie within the requested UTC day;
- zero invalid rows.

Underlying trade-ID gaps between aggregate ranges were observed (BTC/SOL: 401/196 on Dec 24; 498/134 on Dec 25), with zero overlaps. These are retained as ID-range semantics, not silently treated as missing market volume.

## Failed first acquisition and recovery

The first two-day acquisition task 84e2f6a32ac4eea05d0f65a2929abce0 timed out after 240 seconds. The partial BTCUSDT 2026-12-25 file failed its published SHA-256 and was not a valid ZIP; it is rejected and must not be used. BTC/SOL 2026-12-24 archives had matching checksums and CRC. A clean separate retry ccc984965f45db8ab131117a2bcddcc0 then downloaded both 2026-12-25 archives with published SHA-256 matches; the structural validator used those clean retry files.

No existing data was overwritten. The rejected partial archive remains isolated in its original staging folder; the validated 2026-12-25 files are in the separate retry folder.

## Flow totals (descriptive only)

| UTC date | Symbol | Buyer-aggressor base qty | Seller-aggressor base qty | Total base qty |
|---|---|---:|---:|---:|
| 2026-12-24 | BTCUSDT | 151,690.628 | 149,126.657 | 300,817.285 |
| 2026-12-24 | SOLUSDT | 10,199,881.67 | 10,429,781.61 | 20,629,663.28 |
| 2026-12-25 | BTCUSDT | 119,631.411 | 117,480.839 | 237,112.250 |
| 2026-12-25 | SOLUSDT | 7,832,831.03 | 7,974,448.15 | 15,807,279.18 |

These are trade-flow descriptions, not evidence of predictive power, profitability, execution quality or a tradable edge.

## Next validation gate

The four daily USD-M Kline archives for 2026-12-24 and 2026-12-25 have now passed their published SHA-256 checks (BTC/SOL, 356/352 bytes on Dec 24; 356/350 bytes on Dec 25). ZIP CRC, CSV header/row checks and exact base/quote/taker-buy reconciliation are queued as Bridge task 7be7bb6ac5e7b34518b9669338e3cfc1. Only after that task passes should this sample be considered volume-reconciled. A larger multi-week sample and out-of-sample PAPER evaluation are still required before strategy conclusions.

Constraints preserved: PAPER only; no live orders, API keys, paid data, or model/strategy promotion. bookDepth remains percentage-band data, not full historical L2.


### Kline parser schema correction

The first automated reconciliation attempt returned HEADER_MISMATCH for all four Kline files. A separate read-only inspection showed the files have the USD-M Futures header names `quote_volume`, `count`, `taker_buy_volume` and `taker_buy_quote_volume`; the initial parser had expected Spot-style labels. The inspected files contain one 12-column daily data row each. This was a parser expectation mismatch, not evidence of corrupted archives. The corrected USD-M-specific script completed successfully in Bridge task e6f4a8d75d5a4a4b9e8a1f3c7d2b6e90; all four daily reconciliations passed exactly.


### Daily Kline reconciliation — PASS

The corrected USD-M-specific reconciliation script completed through the local Bridge:
- Task: e6f4a8d75d5a4a4b9e8a1f3c7d2b6e90
- Result: exit_code=0; overall_status=VOLUME_RECONCILED.
- All four Kline ZIPs passed published SHA-256, ZIP CRC, exact 12-column USD-M header and daily timestamp-bound checks.
- For BTCUSDT and SOLUSDT on both dates, aggTrades and daily Kline match exactly on base volume, quote volume, taker-buy base volume and taker-buy quote volume (all four differences are zero).

Kline trade counts differ slightly from the sum of aggTrades underlying-ID range widths: BTC/SOL are -156/-27 on Dec 24 and -184/-16 on Dec 25. This count distinction is recorded, not treated as a volume discrepancy; all four volume measures reconcile exactly.

The 24-25 sample is now STRUCTURE_PASS + VOLUME_RECONCILED. The report is stored locally at `%LOCALAPPDATA%\EVA\Project2-Data-Staging\2026-12-24_to_2026-12-25\kline_aggtrades_reconciliation_24_25.json`.
