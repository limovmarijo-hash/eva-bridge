# Project 2 — cycle 66: isolate foreign trades from BTC clock metrics

## Independent finding

After cycle 65 isolated foreign and unidentified order-book events, a parallel source audit found the same contamination in `audit_trade_stream`: it incremented `symbol_mismatches` for foreign trade rows but still included those rows in BTC first/last timestamps, regression checks, side/RPI counts, and trade-to-book clock alignment. The overall archive status was already fail-closed, but the descriptive BTC metrics could still be polluted.

## Isolated correction

Keep counting every CSV row and preserve the foreign/unidentified symbol mismatch counter, then skip the row before it can update BTC-specific timestamps, previous-timestamp state, side/RPI counts, or clock-alignment cursors and histograms.

## Regression

Interleave a foreign or blank-symbol trade with a deliberately later timestamp between two valid BTCUSDT trades. Verify that:
- row count and symbol mismatch remain visible;
- BTC first/last timestamps and regression count use only BTC rows;
- taker-side and RPI counts exclude the foreign row;
- TS/CTS clock alignment matches only the two BTC trades and retains the expected preceding-message ages;
- the audit remains non-successful when symbol mismatches are present.

## Scope and safeguards

Historical/PAPER-only diagnostic correction. No strategy changes, live trading, credentials, paid data, secrets, new dependencies, or local Lenovo changes. This complements cycle 65's order-book event isolation; both keep foreign input visible without allowing it to contaminate BTC-specific observations.

Draft/unmerged; stacked on Project 2 cycle 65, not main.
