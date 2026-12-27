# Project 2 — Binance USD-M aggTrades checksum acquisition
Date: 2026-12-28 (Europe/Zagreb)  
Branch: `research/project2-data-ingest-2026-12-28`  
Source: official Binance Data Vision daily USD-M Futures aggTrades archives  
UTC data date: 2026-12-26

## Purpose
This is a narrow data-acquisition checkpoint for the existing signed-aggressive-flow research path. It does not change any strategy, model, PAPER setting, or existing data protocol.

## Local acquisition result
The archives and official checksum sidecars were downloaded through the local EVA Bridge to a new, dedicated staging directory under LocalAppData. Existing project files were not overwritten and no market data was committed to GitHub.

| Symbol | Archive bytes | Official SHA-256 | Locally calculated SHA-256 | Checksum |
|---|---:|---|---|---|
| BTCUSDT | 14,968,043 | `15ad900ffb6b22607ac35e236968b95f3340c5ae0b019cfa958f90fc522605c7` | `15ad900ffb6b22607ac35e236968b95f3340c5ae0b019cfa958f90fc522605c7` | PASS |
| SOLUSDT | 2,048,152 | `680add4c11642b1bb714227e4597e499baab4b0af1275f70a9747c018ca8dc73` | `680add4c11642b1bb714227e4597e499baab4b0af1275f70a9747c018ca8dc73` | PASS |

Exact official archive paths:
- `https://data.binance.vision/data/futures/um/daily/aggTrades/BTCUSDT/BTCUSDT-aggTrades-2026-12-26.zip`
- `https://data.binance.vision/data/futures/um/daily/aggTrades/SOLUSDT/SOLUSDT-aggTrades-2026-12-26.zip`

Exact sidecars were fetched from the corresponding archive URLs with `.CHECKSUM` appended. Both local SHA-256 values exactly match the published sidecar values.

## Verification boundary
**Verified:** the two archive files were fetched successfully and their SHA-256 digests match the official sidecars.

**Not yet verified at this checkpoint:**
- ZIP CRC/member integrity;
- CSV schema and row counts;
- aggregate ID monotonicity, duplicates, or gaps;
- timestamp units and full UTC-day coverage;
- synchronization with any L2 order-book dataset.

A follow-up read-only parser task was queued through Bridge to perform ZIP CRC and CSV structural checks. Its result must be inspected before any dataset is promoted beyond checksum-verified status.

## Research restrictions
- These are trade-only aggTrades. They do not establish L2 order-flow imbalance, microprice, queue position, or maker-fill probability.
- No backtest, markout, PnL, or profitability conclusion was run or claimed.
- No live orders, funded activity, trading API keys, or external subscriptions were used.
- Keep Spot and USD-M data formats and timestamp rules separate.
- Do not silently fill ID/time gaps or infer complete coverage from a valid checksum.

## Next gate
1. Confirm ZIP CRC and CSV schema for both archives.
2. Record row counts, first/last aggregate IDs, ID gaps/duplicates, timestamp unit, and first/last UTC timestamp.
3. If any structural issue appears, mark the relevant symbol/date for review rather than silently repairing it.
4. Only then identify an independently documented synchronized L2 source; until that exists, keep research limited to trade-flow observations.
5. Preserve the existing Project 2 code and all PAPER-only guardrails.

**Status:** both archive checksums verified; content validation and L2 acquisition remain pending.