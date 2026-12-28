# Project 2 — Binance bookDepth and true L2 availability audit
Date checked: 2026-12-28 (Europe/Zagreb)  
Branch: `research/project2-data-ingest-2026-12-28`

## Executive finding
Do not describe Binance Vision `bookDepth` as a true historical L2 order book. It is a coarse percentage-band depth export. Binance's public-data repository collaborator stated on 2026-10-06 that historical L2 data and its download script are no longer provided; USD-M `bookTicker` history ends on 2024-03-30. A separate open issue reports a semantic defect in USD-M daily `bookDepth` exports since 2026-09-03: near-mid ask bands can freeze while published checksums still match.

This means:
- the official free public archive is not a current full-L2 source;
- `bookDepth` may still be a limited coarse-liquidity input, but only after per-date/per-symbol quality checks;
- it cannot support price-level reconstruction, queue position, true L2 OFI, or level-by-level execution replay.

## 1. Official Binance repository evidence

### Historical L2 no longer provided
Binance Public Data issue #371 contains a collaborator response dated 2026-10-06 stating that historical order-book L2 data and its download script are no longer provided. The same response states that USD-M `bookTicker` history ends 2024-03-30 (COIN-M ends 2024-10-14), and that there is no public order-book data before 2023-05.

Source: https://github.com/binance/binance-public-data/issues/371

### USD-M bookDepth archive quality issue
Binance Public Data issue #496 remains open in the repository at the time of this check. It reports that, since approximately 2026-09-03 12:00 UTC, the nearest ask-side percentage bands in USD-M daily `bookDepth` exports have frozen values for entire days. The report covers multiple symbols and notes that the delivered ZIPs still match their published SHA-256 checksums. Thus, checksum validity did not detect the semantic archive defect.

The issue describes 2,880 nominal daily snapshots at 30-second cadence and recommends measuring distinct `notional/depth` values per percentage band. It documents very low distinct-value counts in affected ask bands and internally inconsistent/crossed snapshots.

Source: https://github.com/binance/binance-public-data/issues/496

## 2. Dataset semantics
The public `bookDepth` family is percentage-band depth, not a sequence of individual bid/ask price levels and incremental level updates. Its fields are documented in public archive examples as timestamp, percentage band, depth, and notional. This is useful only as a coarse summary of resting liquidity around the mid-price.

It does not provide:
- individual price levels and quantities;
- incremental depth updates needed to rebuild a historical order book;
- queue priority or queue position;
- reliable level-by-level fill simulation;
- proof of the exchange book's state between 30-second snapshots.

## 3. Decision for Project 2
1. Keep the primary research path strictly PAPER and non-commercial as already defined by the current Binance Vision licence audit.
2. Do not claim or label `bookDepth` as L2.
3. Do not use it to calculate true L2 OFI, microprice, queue position, or maker-fill probability.
4. A one-day same-date `bookDepth` probe may be used only to test whether a coarse depth-band feature is viable. It must include checksum, ZIP CRC, expected 30-second timestamp coverage, per-band row counts, distinct depth/notional/price-ratio counts, and detection of frozen bands.
5. A checksum match is necessary but not sufficient. If the nearest ask bands are frozen or snapshots are internally inconsistent, mark that symbol/date unusable for those features.
6. Do not use paid data, paid APIs, account whitelisting, or trading keys to work around the absence of public historical L2.
7. Do not promote third-party L2 vendors as a solution until their price, free-tier limits, licence, historical coverage, raw schema, and receive/publication timestamp provenance have been independently verified.

## 4. Same-date local probe — checksum result

The local EVA Bridge downloaded the matching daily USD-M `bookDepth` archives for 2026-12-26 and verified their SHA-256 values against the official sidecars:

| Symbol | Archive bytes | SHA-256 | Checksum |
|---|---:|---|---|
| BTCUSDT | 552,696 | `bbe9f01c7bc69e121dd863714f93eb825d9669b2d0a3ffabb49e20b77dcee311` | PASS |
| SOLUSDT | 559,161 | `266d12dee892f0b7d4be9f482e178f618b7c15b72976c4be5aad5b9e9c7b2d1c` | PASS |

This is only a transfer-integrity result. It does not show that the bands are fresh or internally consistent. A read-only local parser is queued to test ZIP CRC, the four-column schema, 30-second cadence, 2,880 snapshots, band completeness, per-band distinct depth/notional and notional-to-depth ratios, cumulative monotonicity, and near-mid bid/ask crossing.

## 5. Same-date bookDepth quality probe — first pass

The local parser task `f88e5d43e2d148f79f4c20e2c6fca1a1` completed successfully at the process level (`exit_code=0`). Its data-quality classification remains `REVIEW_REQUIRED` because the initial cadence test required every adjacent timestamp to differ by exactly 30 seconds.

Confirmed for **both BTCUSDT and SOLUSDT** on 2026-12-26:
- SHA-256 matches official sidecar; ZIP CRC passes.
- CSV header is `timestamp,percentage,depth,notional`.
- 34,560 rows = 2,880 unique snapshots × 12 expected percentage bands.
- All 12 bands are present: -5, -4, -3, -2, -1, -0.2, +0.2, +1, +2, +3, +4, +5.
- No missing/extra bands per snapshot and no duplicate timestamp-band pairs.
- No cumulative depth/notional monotonicity violations.
- No crossed near-mid snapshots under the tested +0.2/-0.2 notional-to-depth comparison.
- No band is frozen under the conservative test of 100 or fewer distinct notional/depth ratios; BTC bands have 2,859–2,880 distinct ratios and SOL bands 2,873–2,879.
- First timestamp is 00:00:02 UTC and last is 23:59:30 UTC, within the requested UTC day.

The first exact-30-second test was too strict. A follow-up measured the full interval distribution: for each symbol, 2,879 intervals comprise 2,014 exactly 30-second intervals, with all remaining intervals between 25 and 35 seconds; mean 29.9993 seconds and median 30 seconds. The same distribution appears for both symbols, consistent with a shared export schedule with small timing jitter rather than missing snapshots. The final header-aware parser uses a conservative 25–35-second cadence tolerance.

Final task: `d0a2656739cfaf8146e867baa458ecd4` completed with `exit_code=0`, `overall_status=STRUCTURE_PASS` for both symbols. Both datasets have 2,880 snapshots, 34,560 rows, 12 bands per snapshot, no missing/extra bands, no duplicate timestamp-band pairs, no cumulative monotonicity violations, no crossed near-mid snapshots, and no bands with 100 or fewer distinct notional/depth ratios. BTC band ratios have 2,859–2,880 distinct values; SOL has 2,873–2,879.

The reported September frozen-band defect is **not observed** in these two symbols on this one date under the tested distinct-ratio criterion. This does not invalidate the open issue or guarantee other dates/symbols are healthy. No depth feature has been promoted into the strategy.

## 6. Forward-only route to real-time L2 capture

Although historical full L2 is not publicly archived, Binance documents a public USD-M Futures diff-depth stream and a REST depth snapshot:
- WebSocket diff updates: `<symbol>@depth@500ms` or `<symbol>@depth@100ms` on `wss://fstream.binance.com`;
- REST snapshot: `GET https://fapi.binance.com/fapi/v1/depth?symbol=BTCUSDT&limit=1000` (symbol substituted per instrument);
- stream fields include event time `E`, transaction time `T`, first/final update IDs `U/u`, previous-event final ID `pu`, and bid/ask level updates `b/a`.

Binance's local-book procedure is strict: buffer stream events, fetch the snapshot, discard obsolete events, apply the first event that bridges the snapshot's `lastUpdateId`, then require each subsequent event's `pu` to equal the previous event's `u`. If continuity breaks, discard the local book and resynchronize from a new snapshot. Quantities are absolute level quantities; zero removes a price level.

Important view distinction: the standard diff-depth stream excludes Retail Price Improvement (RPI) orders. Binance separately documents an `@rpiDepth@500ms` stream that includes RPI orders. Since aggTrades can include RPI activity without a special tag, standard depth and aggTrades are not automatically a like-for-like view. Keep standard and RPI streams separate until their snapshot/update semantics and merge rules are validated.

This is a forward-only collection opportunity; it cannot recreate the missing 2026-12-26 historical L2. A future collector should be read-only, start with the lower-load 500ms stream, preserve raw events plus local receive timestamps, use bounded memory and daily append-only files, and stop/resync on any `pu` continuity break. No collector, scheduled task, or background process has been enabled in this checkpoint.

Official documentation:
- USD-M Futures diff-depth and RPI streams: `https://developers.binance.com/docs/derivatives/usds-margined-futures/websocket-market-streams/Diff-Book-Depth-Streams`
- Correct local order-book synchronization: `https://developers.binance.com/docs/derivatives/usds-margined-futures/websocket-market-streams/How-to-manage-a-local-order-book-correctly`

## 6. Current scope and next action
The separate 2026-12-26 USD-M aggTrades checkpoint is complete, not merely underway. Local Bridge task `66ca5b581a85be06637f7960cdae0bd4` downloaded BTCUSDT and SOLUSDT archives; both official SHA-256 values matched, ZIP CRC and seven-column schema passed, aggregate IDs were continuous, timestamps covered the full UTC day, and all four daily Kline volume measures reconciled exactly for both symbols. Full evidence: `BINANCE_UM_AGGTRADES_CHECKSUM_PROBE_2026-12-26.md`. Do not repeat this acquisition.

The 2026-12-26 `bookDepth` probe described above is also complete with `STRUCTURE_PASS` for both symbols. It is percentage-band data only, not full L2.

The 2026-12-20 BTCUSDT/SOLUSDT aggTrades archives were acquired and structurally validated; their daily-Kline reconciliation is complete. BTCUSDT is `REVIEW_REQUIRED` (Kline − aggTrades −0.214 BTC / −9,933.51620 USDT; taker-buy differences zero), while SOLUSDT is `VOLUME_RECONCILED`. The 2026-12-21 BTCUSDT comparison is also `REVIEW_REQUIRED` (+0.194 BTC / +9,032.98220 USDT; taker-buy −0.020 BTC / −900.53400 USDT), while SOLUSDT reconciles. BTC 22/23 remain `KLINE_REVIEW_REQUIRED`; BTC 24–26 and SOL 20–26 reconcile exactly. The BTC 20–23 daily differences cancel exactly in aggregate across all four volume measures, but the cause is unproven. The read-only per-minute reconciler and nine tests have been executed on the Windows host. BTC per-minute differences are localized to UTC day-edge residuals; SOL has many minute-level differences but all contiguous-range and daily totals cancel. Both symbols show equal-and-opposite adjacent-minute pairs. Exact timestamp semantics remain unverified; inspect raw aggTrades around the largest pairs before promoting intraday flow features. Keep aggTrades, percentage-band bookDepth and any future live L2 stream separate.

**Status:** true historical Binance L2 is not available from the current public archive path; the 2026-12-26 BTCUSDT and SOLUSDT `bookDepth` samples passed the stated coarse-band quality checks, but remain percentage-band summaries, not full L2.