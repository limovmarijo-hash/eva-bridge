# Project 2 — cycle 65: isolate foreign order-book events from BTC clock metrics

## Independent finding

Review of the separate Bybit daily archive audit found that `audit_orderbook_lines` counted foreign-symbol and missing-symbol events as mismatches, but continued processing their timestamps, sequence fields, depth observations, and optional clock arrays. Although the final archive status became `REVIEW_REQUIRED`, the published BTC-specific time bounds and trade-to-book clock alignment could still be contaminated by another market's events.

The newer trade/book matcher already rejects foreign or unidentified book events before applying them. The daily archive audit needed the same symbol-isolation boundary.

## Isolated correction

After retaining the mismatch/missing-symbol counter, skip the event before it contributes to BTC timestamp/CTS regression checks, update/sequence checks, depth observations, or clock arrays. Keep generic archive message counts and message-type counts intact so the rejected input remains visible.

## Regression

Add deterministic foreign-symbol and missing-symbol cases with deliberately later timestamps and large depth payloads interleaved between valid BTCUSDT events. Assert that:
- the mismatch or missing-field counter remains visible;
- BTC first/last timestamps and CTS values use only BTC events;
- no false BTC clock regressions are introduced;
- optional clock arrays contain only BTC timestamps;
- foreign depth payloads do not inflate BTC depth metrics;
- generic archive message counts still include the rejected event.

## Scope and safeguards

Historical/PAPER-only data-quality correction. No strategy, live trading, credentials, paid data, secrets, new dependencies, or local Lenovo changes. The overall archive audit remains fail-closed when any foreign or unidentified event is present.

Draft/unmerged; stacked on Project 2 cycle 64, not main.
