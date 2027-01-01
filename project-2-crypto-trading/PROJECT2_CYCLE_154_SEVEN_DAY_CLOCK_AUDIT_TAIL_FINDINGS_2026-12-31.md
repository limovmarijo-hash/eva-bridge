# Project 2 — cycle 154: record seven-day clock-audit tail findings

## Scope and evidence

This is a research note based on the completed GitHub Actions run for Project 2 cycle 153:

- Workflow run: 52934978769
- Run head: `b201d28a39e2cbf1d8bd9e4027651c2fdbcf4c44`
- Audit window: 2026-12-14 through 2026-12-20 UTC (seven consecutive days)
- Artifact: `bybit-btc-multiday-archive-audit-cycle84`
- SHA-256 of extracted `bybit-btc-multiday-audit.json`: `0513df865b5b267c62148c434194d264721318bfaa83038859a0f0f99f7b2bcc`

## Verified aggregate results

- Overall status: `MULTI_DAY_ARCHIVE_CLOCK_AUDIT_OK`
- All seven daily checks passed; cross-day trade timestamps, order-book transport `ts`, and exchange `cts` chronology checks all passed.
- 27,110,593 trade rows were audited.
- 6,045,634 order-book messages were audited: 17 snapshots and 6,045,617 deltas.
- Two order-book reset snapshots were observed on 2026-12-15.
- All daily reports recorded zero parse errors, symbol mismatches, missing required fields, timestamp regressions, `cts` regressions, update-ID regressions, and sequence regressions.

## Tail-latency observation — do not overread the green status

The p99 preceding-book age was stable across all seven days: 99 ms on transport `ts` and 98 ms on exchange `cts`. The maximum values were not similarly stable:

| UTC day | Maximum age by `ts` | Maximum age by `cts` |
|---|---:|---:|
| 2026-12-14 | 299 ms | 287 ms |
| 2026-12-15 | 11,873 ms | 11,875 ms |
| 2026-12-16 | 188 ms | 196 ms |
| 2026-12-17 | 3,646 ms | 3,648 ms |
| 2026-12-18 | 193 ms | 195 ms |
| 2026-12-19 | 423 ms | 425 ms |
| 2026-12-20 | 222 ms | 224 ms |

The current audit's passing status establishes the implemented schema, integrity, daily-boundary, chronology, and clock-alignment checks. It does **not** establish a maximum freshness/latency service level: no hard maximum preceding-book-age threshold is enforced by these checks. The 11.875-second and 3.648-second maxima therefore remain observations requiring separate investigation, not reasons to silently reinterpret the passing status or to claim the data is uniformly fresh.

## Next safe research step

Inspect the raw trade/book neighborhoods around the two maximum-age observations, separately under `ts` and `cts`, and determine whether each is caused by an initial book gap, a reset/replacement interval, or a genuine message-coverage gap. Preserve the existing PAPER-only scope. Do not introduce a latency cutoff, modify matching behavior, or make trading/profitability claims until the event-level cause and an independently justified threshold are established.

## Safety and change scope

Documentation only. No replay/matching logic, strategy, thresholds, fills, fees, slippage, live trading, exchange accounts, orders, funds, credentials, secrets, paid services, new dependencies, or local Lenovo/EVA runtime changed. Draft/unmerged; stacked on cycle 153, not `main`.
