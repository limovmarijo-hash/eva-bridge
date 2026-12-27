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

## Content validation — format correction
A first parser attempt confirmed `ZIP CRC = PASS` for both archives, but flagged `COLUMN_COUNT_7` because that first draft incorrectly assumed eight columns. This was a parser assumption error, not evidence of damaged data.

The official Binance Public Data README specifies that USD-M Futures aggTrades archives contain **seven** columns:
1. aggregate trade ID;
2. price;
3. quantity;
4. first underlying trade ID;
5. last underlying trade ID;
6. timestamp;
7. buyer-is-maker flag.

The same official source's USD-M example uses a 13-digit millisecond timestamp. Do not copy the Spot eight-column layout or the Spot microsecond timestamp rule into this futures parser.

Source: `https://github.com/binance/binance-public-data/blob/master/README.md`

A corrected seven-column parser has been queued through the local Bridge. Its result must be inspected before row counts, ID continuity, or full-day coverage are treated as verified.

## Verification boundary
**Verified:**
- both ZIPs downloaded;
- both SHA-256 values match official sidecars;
- ZIP CRC/member integrity test passed for both archives;
- the observed CSV row width is seven fields for both archives;
- official documentation independently confirms the seven-field USD-M layout.

**Still pending:**
- complete row counts;
- aggregate ID monotonicity, duplicates, and gaps;
- timestamp monotonicity and full UTC-day coverage;
- final corrected-parser status;
- synchronization with any L2 order-book dataset.

## Research restrictions
- These are trade-only aggTrades. They do not establish L2 order-flow imbalance, microprice, queue position, or maker-fill probability.
- No backtest, markout, PnL, or profitability conclusion was run or claimed.
- No live orders, funded activity, trading API keys, or external subscriptions were used.
- Keep Spot and USD-M data formats and timestamp rules separate.
- Do not silently fill ID/time gaps or infer complete coverage from a valid checksum.

## Next gate
1. Inspect the corrected seven-column parser result.
2. Record row counts, first/last aggregate IDs, ID gaps/duplicates, timestamp unit, and first/last UTC timestamp.
3. If any structural issue appears, mark the relevant symbol/date for review rather than silently repairing it.
4. Only then identify an independently documented synchronized L2 source; until that exists, keep research limited to trade-flow observations.
5. Preserve the existing Project 2 code and all PAPER-only guardrails.

**Status:** both archive checksums and ZIP CRCs verified; official seven-column schema confirmed; full row/ID/time validation and L2 acquisition remain pending.