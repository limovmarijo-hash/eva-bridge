# Project 2 — cycle 82: preserve three-day quote-freshness evidence

## Exact-head provenance

- Source PR: #381, cycle 81.
- Verified code head: `514aa2c87530b91b072c0d1fc6da56ba4be7b800`.
- Exact-head GitHub Actions run: [#52695515638](https://github.com/limovmarijo-hash/eva-bridge/actions/runs/52695515638).
- All 15 jobs completed: 14 succeeded and the separate `clock-alignment-audit` job was skipped. All executed Python 3.10–3.14, Windows, three-day trade/book audit, and three-day price-match jobs succeeded.
- Price-match artifact: `bybit-btc-multiday-price-match-cycle78`, artifact ID `18218760795`.
- Artifact ZIP SHA-256 independently recomputed after download: `1c27effcf2a1383bfdad81247f33cc18d8e4fd8602569d1e5d37598092cc9624`.
- Report status: `MULTI_DAY_TRADE_BOOK_MATCH_AUDIT_OK`; checked at `2026-12-30T06:43:44.110307Z`.

## Three-day integrity result

The public BTCUSDT archives for 2026-12-18 through 2026-12-20 UTC all passed their individual trade, order-book, CRC, schema, replay, final-snapshot, and UTC-bound checks. Cross-day trade timestamps, book TS, and book CTS chronology all passed.

| UTC day | Trade rows | Order-book messages | Delta messages |
|---|---:|---:|---:|
| 2026-12-18 | 4,132,053 | 863,907 | 863,905 |
| 2026-12-19 | 2,502,978 | 863,118 | 863,116 |
| 2026-12-20 | 2,633,511 | 863,238 | 863,236 |
| **Total** | **9,268,542** | **2,590,263** | **2,590,257** |

There were zero invalid trade rows. 9,268,132 trades had a preceding reconstructed book; 410 occurred before the first book message and remain separately excluded from the matched denominator. All six per-day source archive SHA-256 values are retained in the original workflow artifact, not duplicated here.

## Quote-age and nested freshness findings

Quote age is defined as trade timestamp in milliseconds minus the latest applied preceding order-book event CTS. It is not exchange matching latency or network latency.

| Side | Trades | Mean quote age | Maximum quote age |
|---|---:|---:|---:|
| Buy | 4,617,632 | 49.2807 ms | 199 ms |
| Sell | 4,650,500 | 49.2454 ms | 425 ms |

Freshness-window counts are cumulative and inclusive:

| Maximum quote age | Buy trades | Buy coverage | Sell trades | Sell coverage |
|---:|---:|---:|---:|---:|
| 10 ms | 524,862 | 11.3665% | 534,495 | 11.4933% |
| 50 ms | 2,375,207 | 51.4378% | 2,395,201 | 51.5042% |
| 100 ms | 4,616,223 | 99.9695% | 4,648,923 | 99.9661% |
| 250 ms | 4,617,632 | 100.0000% | 4,650,496 | 99.9999% |
| 500 ms | 4,617,632 | 100.0000% | 4,650,500 | 100.0000% |
| 1,000 ms | 4,617,632 | 100.0000% | 4,650,500 | 100.0000% |

The nested counts are monotonic for both sides. The small gap between the 250 ms and 500 ms Sell windows accounts for four trades; the observed Sell-side maximum is 425 ms. The 100 ms window covers almost all matched trades in this three-day sample, but this is a descriptive property of these archives, not a validated execution threshold.

## Price-presence interpretation

At the broad all-matched-trades aggregation, exact opposite-book price presence was 89.6622% for Buy and 89.8575% for Sell. Exact best-opposite-price presence was 27.4442% and 27.8360%, respectively. These measures are descriptive comparisons against the preceding reconstructed visible book.

They do **not** establish fills, executable quantity, queue position, hidden/RPI liquidity, exchange matching priority, latency, or profitability. The freshness-window price-presence percentages use the eligible trades in each window as their denominator; they must not be read as fill rates. No strategy, signal, parameter, or trading decision is changed by this report.

## Scope and safeguards

Historical/PAPER research only. No live trading, exchange credentials, accounts, orders, funds, secrets, paid services, new dependencies, or local Lenovo/EVA runtime changes. The workflow artifact is evidence; raw public archives were not committed. This documentation-only cycle preserves the exact-head findings from cycle 81 and does not change matcher behavior.

Draft/unmerged; stacked on Project 2 cycle 81, not main.
