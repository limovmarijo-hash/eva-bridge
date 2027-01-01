# Project 2 — cycle 165: preserve sub-millisecond trade timestamps

The first exact-head archive run exposed a real Bybit BTC trade timestamp with sub-millisecond precision. Rejecting that value would make the archive scan fail on valid source data; truncating it would silently lose precision.

The scanner now retains trade timestamps as exact Decimal milliseconds for interval comparisons and serializes the exact value as a decimal string in first/last trade locators. It no longer rounds or truncates to integer milliseconds. A synthetic regression uses 1.0001 seconds and proves that 1000.1 ms is retained inside the inclusive interval.

The archive run that motivated this correction failed closed with `trade_timestamp_precision_invalid`; it is not counted as a passing archive scan. Re-run both real archive dates on this corrected exact head.

Data-integrity only. No strategy, replay matching, fees, slippage, live trading, credentials, paid services, new dependencies or local runtime changes. PAPER/research-only. Draft/unmerged; stacked on Project 2 cycle 164, not `main`.
