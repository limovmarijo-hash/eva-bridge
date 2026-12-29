# BTCUSDT aggTrades vs daily Kline — discrepancy review

Date: 2026-12-28
Scope: 2026-12-20 through 23 USD-M Futures
Status: all four daily Kline files pass SHA-256, ZIP CRC, schema and UTC-day checks; BTC daily reconciliation remains REVIEW_REQUIRED on each day. SOLUSDT reconciles on all four dates.

## Sign convention

The existing `reconcile_aggtrades_daily_kline.py` computes:

`difference = daily Kline − aggTrades`

Positive means the Kline total is greater; negative means the aggTrades total is greater. The four fields are base volume, quote volume, taker-buy base and taker-buy quote.

## Observed BTCUSDT differences

| UTC date | Kline − aggTrades base | Kline − aggTrades quote | Taker-buy base difference | Taker-buy quote difference | Seller-side difference* | Status |
|---|---:|---:|---:|---:|---:|---|
| 2026-12-20 | −0.214 BTC | −9,933.51620 USDT | 0 | 0 | −0.214 BTC / −9,933.51620 USDT | REVIEW_REQUIRED |
| 2026-12-21 | +0.194 BTC | +9,032.98220 USDT | −0.020 BTC | −900.53400 USDT | +0.214 BTC / +9,933.51620 USDT | REVIEW_REQUIRED |
| 2026-12-22 | −3.275 BTC | −157,326.025 USDT | same as total | same as total | 0 | REVIEW_REQUIRED |
| 2026-12-23 | +3.295 BTC | +158,226.559 USDT | same as total | same as total | 0 | REVIEW_REQUIRED |

*Seller-side difference is derived as total-volume difference minus taker-buy difference; it is a diagnostic decomposition, not an independent source measurement.

Underlying trade-ID range diagnostics:
- 2026-12-20: Kline trade count 4,220,905; underlying ID-range width 4,221,082; difference −177.
- 2026-12-21: Kline trade count 5,039,586; underlying ID-range width 5,039,674; difference −88.
- 2026-12-22: Kline trade count 7,618,201; underlying ID-range width 7,618,431; difference −230.
- 2026-12-23: Kline trade count 5,565,483; underlying ID-range width 5,565,541; difference −58.

The ID-range width is not aggTrades row count and must not be interpreted as a direct missing-row count.

## What this establishes

1. The 20 Dec and 21 Dec seller-side differences are exactly equal and opposite: −0.214 BTC / −9,933.51620 USDT, then +0.214 BTC / +9,933.51620 USDT.
2. The 21–23 Dec taker-buy differences sum exactly to zero: −0.020 − 3.275 + 3.295 = 0 BTC, with quote differences −900.53400 − 157,326.025 + 158,226.559 = 0 USDT.
3. Across all four days (20–23 Dec), Kline-minus-aggTrades differences sum exactly to zero for total base volume, total quote volume, taker-buy base and taker-buy quote.
4. This exact multi-day cancellation is consistent with a possible difference in daily bucket allocation, but does not prove a timestamp-boundary cause. The sign and aggressor-side patterns vary by date.
5. The daily Kline archives themselves pass their integrity and structure checks; SOLUSDT matches all four volume measures on all four dates.
6. The official aggTrades archives pass their checksum and structural validation. A checksum pass proves the local bytes match the published archive, not that aggTrades and Kline use identical inclusion rules.

No common correction factor, interpolation or quantity scaling is justified. Daily BTC flow buckets for 20–23 Dec remain REVIEW_REQUIRED; cumulative four-day volume conservation is a useful diagnostic, not permission to use unverified intraday buckets.

## Next diagnostic

With the full 2026-12-20–23 archive set now checksum- and structure-validated, an isolated read-only per-minute reconciler and nine unit/end-to-end tests have been added to the research branch. The test suite passed in the authoring environment. Local Bridge task `20261228040105000000000000000000` is queued to re-download the pinned script/tests, verify their Git blob hashes, rerun the tests on the Windows host, then reconcile BTCUSDT 20–23 Dec:
- stream each aggTrades ZIP and bucket rows by UTC minute;
- compare base/quote and buyer-aggressor base/quote totals against the corresponding 1m Kline row;
- report only mismatch minutes, totals and the largest per-minute deltas;
- verify that per-minute deltas sum to the known daily deltas;
- preserve all source ZIPs and existing reports.

This can localize the discrepancy without changing source data. Do not infer the cause until the per-minute comparison and any relevant Binance data-definition checks are complete.

## Per-minute reconciliation results (20–23 Dec)

The read-only reconciler and nine unit/end-to-end tests were executed on the Windows staging host. All tests passed. BTC task `20261228040105000000000000000000` produced `DAILY_DELTA_LOCALIZED`; report SHA-256: `49140aba1ae44b6e3d65541592e532967dfa714cab89d67649ca9f3eafd5d477`. Per-minute sums matched the existing daily reports for all four measures on all four dates.

| UTC date | BTC mismatched minutes | Contiguous mismatch ranges | Ranges with non-zero net delta |
|---|---:|---:|---:|
| 2026-12-20 | 201 | 84 | 1 |
| 2026-12-21 | 237 | 97 | 2 |
| 2026-12-22 | 302 | 114 | 2 |
| 2026-12-23 | 220 | 91 | 1 |

The complete non-zero net ranges are only at UTC day edges:

| UTC minute | Base delta | Quote delta | Taker-buy base | Taker-buy quote | Side |
|---|---:|---:|---:|---:|---|
| 20 Dec 23:59 | −0.214 BTC | −9,933.51620 USDT | 0 | 0 | seller |
| 21 Dec 00:00 | +0.214 BTC | +9,933.51620 USDT | 0 | 0 | seller |
| 21 Dec 23:59 | −0.020 BTC | −900.53400 USDT | −0.020 BTC | −900.53400 USDT | buyer |
| 22 Dec 00:00 | +0.020 BTC | +900.53400 USDT | +0.020 BTC | +900.53400 USDT | buyer |
| 22 Dec 23:59 | −3.295 BTC | −158,226.55900 USDT | −3.295 BTC | −158,226.55900 USDT | buyer |
| 23 Dec 00:00 | +3.295 BTC | +158,226.55900 USDT | +3.295 BTC | +158,226.55900 USDT | buyer |

Across BTC 20–23, 380 of 386 contiguous mismatch ranges (98.45%) have zero net difference across all four measures; only six ranges carry residuals, all at the UTC day edges listed above. For SOL, all 106 of 106 contiguous mismatch ranges across 20–23 have zero net difference. Every other contiguous BTC mismatch range has a net sum of zero across its minutes. The largest individual-minute differences often appear as equal-and-opposite adjacent-minute pairs (for example BTC 21 Dec 16:49/16:50 and BTC 22 Dec 03:59/04:00). This is consistent with minute-bucket reassignment; it is not evidence of missing total volume.

A SOLUSDT control run, task `20261228040401000000000000000000`, also returned `DAILY_DELTA_LOCALIZED` despite exact daily reconciliation. It found 44, 55, 65 and 63 mismatched minutes on 20–23 Dec, respectively, but **zero non-zero contiguous-range sums on every date**. Its largest minute differences also form equal-and-opposite adjacent-minute pairs (e.g. SOL 20 Dec 14:01/14:02: −377.12/+377.12 SOL). This shows that minute-level allocation differences are not unique to BTC and can cancel fully within each day.

### Interpretation and next step

The BTC daily residuals are now exactly localized to 23:59 and the following day's 00:00 minute, with equal-and-opposite transfers across each adjacent-day boundary. Separately, both BTC and SOL show many adjacent-minute differences that cancel within contiguous ranges. This is strong evidence of differing minute/day bucket allocation between the two data products, but the exact timestamp/inclusion rule has not yet been established.

Next, inspect the raw aggTrades rows contributing to a small set of the largest equal-and-opposite minute pairs and compare their `transact_time` values with the corresponding Kline minute boundaries. Check the relevant Binance data definitions before attributing the behavior to a specific timestamp rule. Do not adjust data or use these BTC intraday buckets for flow/markout claims until this is understood.

### Official source-definition check

Binance's [public-data README](https://github.com/binance/binance-public-data#data-information) identifies USD-M Futures `aggTrades` archives as data from `/fapi/v1/aggTrades` and USD-M Kline archives as data from `/fapi/v1/klines`. It documents the aggTrades timestamp field and Kline open/close-time fields, but does not state a cross-endpoint rule explaining the observed minute-bucket differences. The [Binance API general information](https://developers.binance.com/en/docs/products/derivatives-trading-portfolio-margin-pro/general-info) states that time/timestamp fields are in milliseconds. These definitions confirm the source endpoints and units, not the precise cause of the allocation pattern.

### Leading mechanism to test: 100 ms aggTrade aggregation

The current USDⓈ-M Futures REST documentation is more specific than the generic archive README: `GET /fapi/v1/aggTrades` aggregates market trades that fill within 100 ms when price and taking side match; the response carries one timestamp `T` for the aggregate. The same documentation says `GET /fapi/v1/klines` bars are uniquely identified by open time and exposes open/close time and volume fields. See the [official USDⓈ-M Futures Market Data reference](https://developers.binance.com/en/docs/catalog/core-trading-derivatives-trading-usd-s-m-futures/api/rest-api/market-data).

A plausible mechanism is that a 100 ms aggregate group straddles a one-minute boundary: the aggTrades archive assigns the aggregate quantity to the single `T` minute, while the Kline volume may allocate the constituent trades to their respective minute bars. This would produce equal-and-opposite adjacent-minute differences and, at midnight, the observed 23:59/00:00 day-edge residuals. This is a leading hypothesis, not a confirmed explanation: the documentation does not specify which constituent timestamp determines `T` for a group spanning a boundary. The raw-row inspection task `20261228041243000000000000000000` is queued to test whether the selected aggregate records lie within 100 ms of those boundaries.

### Raw aggTrades boundary candidates (constituent trades not yet inspected)

The read-only archive scan completed as task `20261228041243000000000000000000`; it verified the relevant archive checksums/ZIP CRCs and produced report SHA-256 `F4D3EAE92AD21F27E153DDDE3788D871CD24033EFA0563E823AAFACF8EC873C3`. It found candidate aggregate rows immediately before the affected boundaries:

- **20 Dec → 21 Dec UTC:** aggTrade `3641938655`, timestamp `23:59:59.976`, quantity `0.216 BTC`, price `46,418.3`, `is_buyer_maker=true`, underlying trade IDs `8558348381–8558348387` (7 IDs). The Kline-minus-aggTrades boundary residual is `−0.214 BTC` on the seller side. The aggregate row is 24 ms before midnight; its size is close to the residual, but not identical.
- **22 Dec → 23 Dec UTC:** aggTrade `3646835961`, timestamp `23:59:59.943`, quantity `3.313 BTC`, price `48,020.2`, `is_buyer_maker=false`, underlying trade IDs `8571007437–8571007458` (22 IDs). The Kline-minus-aggTrades boundary residual is `−3.295 BTC` on the buyer side. This row is 57 ms before midnight; again, the aggregate size is close but not identical.
- **21 Dec 16:49 → 16:50 UTC:** two large seller-aggressor aggregate rows appear at `16:49:59.952` (`23.291 BTC`, 12 underlying IDs) and `16:49:59.993` (`16.583 BTC`, 20 underlying IDs). The adjacent-minute residual is `−12.386/+12.386 BTC` on the seller side.
- **22 Dec 03:59 → 04:00 UTC:** aggTrade `3644187478` appears at `03:59:59.964`, quantity `6.056 BTC`, price `45,828.6`, `is_buyer_maker=true`, underlying IDs `8564282492–8564282554` (63 IDs). It is 36 ms before the minute boundary; the adjacent-minute residual is `−5.917/+5.917 BTC` on the seller side.
- **SOL control, 20 Dec 14:01 → 14:02 UTC:** the adjacent-minute residual is `−377.12/+377.12 SOL`, entirely seller-side. The five-second windows contain many large aggregate rows, but no single top row equals the residual; this is a control showing that the allocation pattern can arise from multiple rows as well.


These are candidate groups, not proof that their constituent trades straddle the boundary. The aggTrades archive exposes only one timestamp per aggregate row; the underlying raw trade timestamps are needed to establish whether IDs on either side of the boundary are combined into one 100 ms aggregate. The next verification is to inspect the raw `trades` archive for these ID ranges, after checking archive size and checksum.

A HEAD-only availability check (task `20261228041925000000000000000000`) returned HTTP 200 for the required daily USD-M raw `trades` archives. Sizes: BTCUSDT 20/21/22/23 Dec = 30.31/36.04/54.37/39.20 MiB; SOLUSDT 20 Dec = 10.82 MiB; total approximately 170.74 MiB. No archive bytes were downloaded by this check. This is a manageable, free public-data control set. Initial download task `20261228042322000000000000000000` failed at PowerShell parsing before any archive download. Corrected retry `20261228042416000000000000000000` timed out at 420 seconds during BTC 22 download. Follow-up read-only inspection `20261228043326000000000000000000` confirmed BTC 20 and BTC 21 raw-trades archives are complete and their SHA-256 values match published sidecars; BTC 22 is partial, BTC 23 and SOL 20 are absent, and no analysis script/report was created. Next: analyse the two already verified BTC archives first, without repeating their downloads. It will compare raw trade-ID ranges and raw per-minute totals with both aggTrades and Klines.



The same official endpoint documentation also states that RPI orders are aggregated without a special distinguishing tag and that only market trades are returned; insurance-fund and ADL trades are not aggregated. Its current REST response schema includes `nq` (normal quantity excluding RPI), but the validated public archive schema used in this sample has only seven columns and no `nq` field. The Kline documentation does not state whether its volume includes precisely the same trade categories. Therefore trade-type inclusion is a second possible source of differences and must not be ruled out. The 100 ms mechanism is the leading explanation for the paired adjacent-minute pattern, not a complete explanation until checked against raw trade records and source inclusion rules.





### Follow-up verification — daily raw-trades/Kline matrix (2026-12-29)

The cycle-37 exact-head workflow independently reconciled the official daily raw-trades and daily Kline archives for BTCUSDT 20–23 Dec and SOLUSDT 20 Dec. All ten archive SHA-256 sidecars and ZIP CRCs passed. Run \`52603265088\`, exact code head \`78dfe819f3c4f9efa150a069e3f555bea65f9c6c\`, completed all seven jobs successfully. Evidence artifact \`18177909903\`; JSON SHA-256 \`de182a0b6e891017e79c1a5a06ee3531702626acccea1c812ad8c9d48293f369\`.

| Pair | Raw/Kline trade count | Base, quote, taker-buy base/quote differences |
|---|---:|---|
| BTCUSDT 20 Dec | 4,220,905 / 4,220,905 | all exactly zero |
| BTCUSDT 21 Dec | 5,039,586 / 5,039,586 | all exactly zero |
| BTCUSDT 22 Dec | 7,618,201 / 7,618,201 | all exactly zero |
| BTCUSDT 23 Dec | 5,565,483 / 5,565,483 | all exactly zero |
| SOLUSDT 20 Dec | 1,349,761 / 1,349,761 | all exactly zero |

This supersedes the earlier pending raw/Kline inclusion check for these five pairs. The previously listed BTC 22/23 and SOL boundary candidates have now also been inspected at raw-constituent level in cycles 33, 35 and 36. Together with the already verified BTC 20/21 and 21 Dec 16:49/16:50 groups, the selected boundary groups show the 100 ms aggregate timestamp-bucketing mechanism across BTC and SOL. The exact REST \`nq\`/RPI semantics remain a separate source-definition caveat for other endpoints/dates; they do not produce a daily raw-trades/Kline discrepancy in the five archive pairs tested here.

For these verified samples, use raw trades or Klines for exact minute-level flow. Do not treat aggTrades minute buckets as constituent-time-exact, and do not infer a universal rule beyond the inspected groups.

## Project boundaries

Project 2 remains PAPER-only. This review is descriptive data-quality work, not a trading signal, backtest, PnL result or profitability claim. No live orders, funded activity, paid data or subscriptions.


### Raw BTC trades verification — 20/21 Dec UTC

A focused read-only scan of the two checksum-verified daily raw-trades archives completed in task `20261228043509000000000000000000`. The source files passed published SHA-256 verification and ZIP CRC while being read to EOF:

- BTCUSDT 2026-12-20: 4,220,905 raw rows; SHA-256 `81d5735908e009291d906b8286d7b4702f6d1ace19bce167bfaac38936dfadc7`.
- BTCUSDT 2026-12-21: 5,039,586 raw rows; SHA-256 `db12f9d46988f6dacc11e2a94d77d9d61d210bc4d1131dfbb7a925eb81082b9b`.

For all four selected minutes (20 Dec 23:59; 21 Dec 00:00, 16:49 and 16:50), raw trades match the Kline exactly in base volume, quote volume, taker-buy base and taker-buy quote. Raw trades differ from aggTrades by equal-and-opposite amounts across the adjacent minutes:

- 20 Dec 23:59: raw-minus-aggTrades = `−0.214 BTC / −9,933.5162 quote`; 21 Dec 00:00 = `+0.214 BTC / +9,933.5162 quote`.
- 21 Dec 16:49: raw-minus-aggTrades = `−12.386 BTC / −561,954.0586 quote`; 16:50 = `+12.386 BTC / +561,954.0586 quote`.

The constituent IDs prove the mechanism:

1. **aggTrade 3641938655, IDs 8558348381–8558348387, total 0.216 BTC.** Seven raw trades span `23:59:59.976` to `00:00:00.064` (88 ms). One trade of `0.002 BTC` belongs to 23:59; six trades totalling `0.214 BTC` belong to 00:00. All seven have `isBuyerMaker=true`; raw quantity, quote and side exactly match the aggTrade row. The aggTrade timestamp equals the first raw trade, so the entire 0.216 BTC aggregate is timestamped into 23:59.
2. **aggTrade 3643410437, IDs 8562192129–8562192148, total 16.583 BTC.** Twenty raw trades span `16:49:59.993` to `16:50:00.002` (9 ms). Nineteen trades totalling `4.197 BTC` belong to 16:49; one trade of `12.386 BTC` belongs to 16:50. All have `isBuyerMaker=true`; raw quantity, quote and side exactly match the aggTrade row. The aggTrade timestamp equals the first raw trade, assigning all 16.583 BTC to 16:49.
3. **aggTrade 3643410435, IDs 8562192116–8562192127, total 23.291 BTC** is a useful negative control: its 12 raw trades span only 2 ms and all belong to 16:49; it does not cross the minute boundary.

**Conclusion for these tested intervals:** the minute-level Kline/aggTrades discrepancies are explained by aggTrade grouping and first-trade timestamp assignment across minute boundaries, not missing raw trades. This confirms the 100 ms grouping mechanism for the 0.216 BTC and 16.583 BTC groups. Do not generalise this proof to every date/symbol until the remaining BTC 22/23 and SOL cases are checked. For exact minute-level reconciliation, use Klines or raw trades; aggTrades minute buckets are not boundary-exact.

The raw JSON report data was successfully parsed with Python's `JSONDecoder.raw_decode`; its only formatting defect is a trailing literal `\\n` written by the first wrapper version. The clean-copy task `20261228044001000000000000000000` completed successfully. Clean report: `raw_trades_BTC20_21_boundary_analysis_clean_2026-12-28.json`, 19,576 bytes, SHA-256 `0A8050228C4CFB2587FD85082C47C0D633EF4F10AE36350A3D1CC4445EF59EDF`; Python JSON parse verified 2 archives, 4 minutes and 3 aggregate groups. The original source analysis file (SHA-256 `E2DDA1476A7ED68B0D5429B9B0E44909AA5FB80EF35A818D57BC4FF319E11911`) was preserved unchanged; only the two-character literal suffix was removed in the separate clean copy. No archive or analysis source was overwritten.


### Historical RPI identifiability — official schema boundary (2026-12-29)

A separate check of the current official USDⓈ-M Futures schemas narrows the remaining RPI caveat:

- The REST `GET /fapi/v1/aggTrades` response documents `nq` as normal quantity excluding trades involving RPI orders, while its endpoint description says RPI orders are aggregated without a special distinguishing tag. The WebSocket aggregate-trade schema explicitly describes `q` as quantity with all market trades and `nq` as normal quantity without RPI trades.
- The official Binance public-data README documents the historical USD-M `aggTrades` archive as seven columns: aggregate ID, price, quantity, first/last trade IDs, timestamp and buyer-maker flag. It does not include `nq`.
- The same archive README documents historical raw `trades` as six columns, without the REST response's `isRPITrade` flag. Therefore the archived files used in this audit cannot be split into RPI and non-RPI volume after the fact.
- The current REST aggTrades endpoint is documented as queryable only within the latest 48 hours. It cannot provide a historical backfill for the 20–23 Dec 2026 sample once that window has passed.

Official references:
- https://developers.binance.com/en/docs/catalog/core-trading-derivatives-trading-usd-s-m-futures/api/rest-api/market-data
- https://developers.binance.info/en/docs/catalog/core-trading-derivatives-trading-usd-s-m-futures/api/ws-streams/market
- https://github.com/binance/binance-public-data#data-information

**Conclusion:** RPI-inclusive versus RPI-excluded historical volume is not identifiable from the selected public archive schemas. Do not infer an RPI-adjusted historical series from `q`, raw `trades`, or the exact daily raw/Kline reconciliation. This is a data-schema limitation, not evidence that the five daily pairs fail to reconcile. For future live capture, persist both `q` and `nq` when the official stream/API exposes them; keep the two quantities distinct. This remains descriptive research, not a trading signal or PnL result.
