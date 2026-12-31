# Project 2 — cycle 144: seven-day BTCUSDT price-match audit findings

## Scope and provenance

This report records the completed seven-day PAPER/research audit enabled by cycle 143. It is an evidence summary, not a change to replay, matching, strategy, thresholds, fills, fees, slippage or trading behavior.

- Symbol: BTCUSDT
- UTC dates: 2026-12-14 through 2026-12-20 (seven daily archives)
- Book depth: 200 levels
- Workflow run: 52909444926
- Head commit: `0764e6aebb4c199352eea232dd1e064346e35466`
- Artifact: `bybit-btc-multiday-price-match-cycle143`
- Artifact ZIP SHA-256: `ef30840296ceac0ee6bfd56479d6aeb85f3930ae41d35ee70a362585e019fae5`
- Generated: 2026-12-31 06:18:22 UTC

All seven trade gzip and order-book ZIP CRC checks completed successfully. The artifact contains 27,110,593 trade rows and 6,045,634 order-book messages. The overall status is `REVIEW_REQUIRED`, not a seven-day pass.

## Daily evidence

| UTC day | Trade rows | Snapshot count | Replacement count | Trades before replacement | Snapshot ID gap events / IDs skipped | Snapshot comparisons | Daily status |
|---|---:|---:|---:|---:|---:|---|---|
| 2026-12-14 | 3,403,138 | 2 | 1 | 0 | 0 / 0 | Match | TRADE_BOOK_MATCH_AUDIT_OK |
| 2026-12-15 | 5,089,266 | 4 | 3 | 1,022 | 0 / 0 | Match; two update-ID reset boundaries | REVIEW_REQUIRED |
| 2026-12-16 | 5,234,188 | 2 | 1 | 0 | 0 / 0 | Match | TRADE_BOOK_MATCH_AUDIT_OK |
| 2026-12-17 | 4,115,459 | 3 | 2 | 43 | 1 / 38 | Intermediate mismatch; final snapshot matches | REVIEW_REQUIRED |
| 2026-12-18 | 4,132,053 | 2 | 1 | 0 | 0 / 0 | Match | TRADE_BOOK_MATCH_AUDIT_OK |
| 2026-12-19 | 2,502,978 | 2 | 1 | 0 | 0 / 0 | Match | TRADE_BOOK_MATCH_AUDIT_OK |
| 2026-12-20 | 2,633,511 | 2 | 1 | 0 | 0 / 0 | Match | TRADE_BOOK_MATCH_AUDIT_OK |

Five of seven days passed the existing strict daily evidence gate. The audit must remain `REVIEW_REQUIRED` until both flagged days are understood; do not convert the aggregate to success by weakening the gate.

## 2026-12-15 — update-ID epoch resets

The archive contains two reset snapshots (update ID returns to 1) and three replacement boundaries. The replay correctly records reset boundaries and skips cross-epoch snapshot comparisons. The available same-epoch snapshot comparison matches, and no snapshot update-ID gap was recorded.

However, 1,022 trades fell inside intervals whose preceding book is uncertain before a replacement snapshot. The multi-day gate intentionally requires this count to be zero. This is a conservative attribution limitation around reset epochs, not evidence that the CRC or CSV parsing failed. Do not remove the gate merely to obtain a green status.

Next investigation: isolate the trade timestamp intervals around both reset boundaries and report their exact duration and trade distribution. Keep those trades excluded from book-attributed price-presence statistics unless the source evidence supports a defensible reconstruction.

## 2026-12-17 — non-reset snapshot gap and replay divergence

The first intermediate snapshot boundary is:

- Previous delta: update ID 1,763,661; cts 1,797,497,785,381; sequence 873,621,608,987.
- Following non-reset snapshot: update ID 1,763,700; cts 1,797,497,789,280; sequence 873,621,634,102.
- Elapsed cts: 3,899 ms; update-ID delta: 39, so 38 IDs are skipped; sequence delta: 25,115.
- Snapshot comparison: ask side 30 extra replay levels, 30 missing levels and 92 size mismatches; bid side 40 extra, 40 missing and 94 size mismatches.
- A later snapshot comparison matches, but that does not erase the earlier mismatch.
- 43 trades fell before the replacement boundary and are also excluded by the current strict gate.

The audit correctly records one snapshot update-ID gap event, 38 skipped IDs and a failed intermediate snapshot comparison. The raw archive's checksums and full-stream consumption succeeded; these facts do not prove that the captured event stream is complete between the two snapshots.

Next investigation: independently inspect the raw 2026-12-17 order-book member around this boundary. Determine whether the 38 missing update IDs are absent from the source archive, whether the snapshot represents an intentional feed discontinuity, or whether the parser/replay grouping is at fault. Preserve the current fail-closed result until that distinction is established. Do not patch matching or replay behavior based only on the aggregate mismatch.

## Interpretation and constraints

This report describes price/side presence against the immediately preceding reconstructed visible L2 book. It is not a fill, queue-position, latency, hidden-liquidity or profitability simulation. It does not authorize live trading.

No exchange accounts, orders, funds, credentials, secrets, paid services, new dependencies or local Lenovo/EVA runtime were changed. PAPER/research only. Draft/unmerged; stacked on Project 2 cycle 143, not `main`.
