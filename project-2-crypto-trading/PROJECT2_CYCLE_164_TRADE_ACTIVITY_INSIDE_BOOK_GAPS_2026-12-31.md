# Project 2 — cycle 164: correlate trade activity inside book-event gaps

Cycle 163 established the complete BTCUSDT order-book event lists within a 20-second window around the two exact maximum-age trade timestamps. It confirmed that no additional book snapshot or delta exists between the last preceding event and the first following snapshot.

This cycle asks the next discriminating question: were BTC trades still being recorded during those order-book event gaps?

The scanner now downloads the matching public BTCUSDT trade archive into the same temporary workspace and streams it once. It derives the exact inclusive interval between the last book event at/before the target and the first book event after the target, independently for `ts` and `cts`. For each clock it records every BTC trade in that interval as summary evidence: trade count, Buy/Sell counts, total size by side, min/max price, and the first/last trade locators. Raw trade and order-book archives are deleted when the temporary workspace closes; only the compact summaries and bounded order-book event windows are uploaded as seven-day artifacts.

The scan fails closed for invalid BTC timestamps, malformed in-gap trade fields, out-of-order trade timestamps inside a gap, missing trade identifiers, or missing book-gap brackets. It does not infer a cause from trade activity, change replay matching, add a freshness SLA, or modify any strategy or trading behavior.

PAPER/research-only. No live trading, accounts, orders, funds, credentials, paid services, new dependencies or local runtime changes. Draft/unmerged; stacked on Project 2 cycle 163, not `main`. Exact-head Python 3.10–3.14 and Windows CI required.
