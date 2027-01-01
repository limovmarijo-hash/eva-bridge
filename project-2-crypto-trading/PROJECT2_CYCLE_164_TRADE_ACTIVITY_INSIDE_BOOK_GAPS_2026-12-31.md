# Project 2 — cycle 164: correlate trade activity inside book-event gaps

Cycle 163 established the complete BTCUSDT order-book event lists within a 20-second window around the two exact maximum-age trade timestamps. It confirmed that no additional book snapshot or delta exists between the last preceding event and the first following snapshot.

This cycle asks the next discriminating question: were BTC trades still being recorded during those order-book event gaps?

The scanner now downloads the matching public BTCUSDT trade archive into the same temporary workspace and streams it once. It derives the exact inclusive interval between the last book event at/before the target and the first book event after the target, independently for `ts` and `cts`. For each clock it records every BTC trade in that interval as summary evidence: trade count, Buy/Sell counts, total size by side, min/max price, and the first/last trade locators. Raw trade and order-book archives are deleted when the temporary workspace closes; only the compact summaries and bounded order-book event windows are uploaded as seven-day artifacts.

The scan fails closed for invalid BTC timestamps, malformed in-gap trade fields, out-of-order trade timestamps inside a gap, missing trade identifiers, or missing book-gap brackets. It does not infer a cause from trade activity, change replay matching, add a freshness SLA, or modify any strategy or trading behavior.

PAPER/research-only. No live trading, accounts, orders, funds, credentials, paid services, new dependencies or local runtime changes. Draft/unmerged; stacked on Project 2 cycle 163, not `main`. Exact-head Python 3.10–3.14 and Windows CI required.


## Verified archive results

Exact-head GitHub Actions run `52957800914` passed all five Python versions, Windows tests, and both public archive scans (7/7 checks). The short-lived artifact `18326706903` contains the bounded order-book windows and trade-gap summaries; raw archives were not uploaded.

| UTC date | Book-gap duration (`ts`) | BTC trades inside gap | Buy / Sell | Sum of `size` by side | Trade price range |
|---|---:|---:|---:|---:|---:|
| 2026-12-15 | 11,893 ms | 738 | 233 / 505 | 10.569 / 35.919 | 44,146.60–44,170.80 |
| 2026-12-17 | 3,901 ms | 43 | 34 / 9 | 0.242 / 0.092 | 45,104.00–45,107.50 |

The `ts` and `cts` summaries agree on all trade counts, side counts, size totals, and price bounds for each date. Their book-gap boundaries differ by only 2–4 ms, and no trade timestamp falls in those small boundary differences.

On 2026-12-15, the first trade in the gap appears 519 ms after the last preceding `ts` book event; the final trade is the target trade itself. The first following book snapshot is 20 ms after that target. On 2026-12-17, the first trade appears 392 ms after the last preceding `ts` book event; again, the final trade is the target trade. The first following snapshot is 255 ms after it.

This establishes that the public BTCUSDT trade archive contains substantial trade activity during intervals with no retained BTCUSDT order-book snapshot/delta in the corresponding archive. It does **not** establish why the book archive has no events in those intervals, whether a feed was interrupted, whether the exchange emitted no updates, or whether any messages were lost upstream. Those remain separate hypotheses requiring independent evidence.
