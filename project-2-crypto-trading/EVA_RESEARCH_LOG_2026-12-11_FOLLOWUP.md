# EVA Crypto Research Follow-up — 2026-12-11

## Scope
PAPER/historical only. No live orders, funded activity, trading API keys, or real funds.

## Re-audit of the 2026-12-11 log and v6 patch
Fetched and read the committed 2026-12-11 research log, Project 2 context, v5 source, v6 source, and v6 tests from the public GitHub repository.

Confirmed:
- v6 is a narrow subclass of v5 and imports `eva_bybit_book_replay_guard_v5`; both files must be deployed together.
- v6 rejects duplicate numeric price keys within each bid/ask delta side by overriding `_apply_side`. It inherits v5 quarantine and snapshot recovery.
- v6 test cases cover duplicate bid/ask rejection, quarantine, distinct price updates, and fresh snapshot recovery.
- The v6 tests are present in GitHub but no test execution was available in this run. They remain authored, not passed.
- v5/v6 still use Python float prices as dictionary keys. This is a known precision/tick-identity risk. Before real archive ingestion, canonicalize price levels to integer ticks using a verified instrument tick size (or exact Decimal representation) and add tests for equivalent decimal strings and adjacent valid ticks.
- v5/v6 retain at most 50 levels per side. This remains a bounded-depth representation, not a full book; any features must state the captured depth and cannot infer liquidity outside it.

## Fresh archive-index check
Reopened the public Bybit Spot BTCUSDT directory:
https://public.bybit.com/spot/BTCUSDT/

The index currently lists the daily object `BTCUSDT_2026-12-10.csv.gz` (as well as files through 2026-12-09 and older monthly/daily files). The exact object URL is:
https://public.bybit.com/spot/BTCUSDT/BTCUSDT_2026-12-10.csv.gz

The web retrieval layer could read the HTML directory index but could not open the compressed CSV.GZ object. A direct Python/urllib request from the execution container failed before HTTP response with DNS resolution error (`Temporary failure in name resolution`). Therefore no archive bytes, HTTP status, content length, SHA-256, gzip CRC, schema, row count, timestamp coverage, duplicate-ID report, or trade replay are available. The directory listing proves the filename is advertised, not that the payload was retrieved or validated.

## Research interpretation
- The 2026-12-11 source-grounded maker-fill study supports a separate M1 hypothesis: estimate fill probability and post-fill markout jointly; never assume passive orders fill or earn the spread. It is not proof of an EVA strategy edge.
- H1 taker directional flow and M1 passive maker remain separate experiments with different execution models.
- Trade-only archives, if obtained, can support conditional markout analysis but cannot provide historical bid/ask, queue position, or executable fill certainty.
- The older TICK fixed-TP results remain excluded as evidence of edge. No prior holdout is reopened or reused.

## Next gate
1. Retrieve one bounded BTCUSDT and SOLUSDT official trade archive payload into a runtime with working network access.
2. Record bytes, SHA-256, gzip CRC, schema, UTC range, row count, duplicate execution IDs, ordering and missing intervals.
3. Validate the Bybit trade parser on actual raw records; preserve taker side, execution ID, trade time and sequence.
4. Run only a trade-only causal conditional-markout study if matching historical L2 cannot be verified; do not model spread/queue/fills from trades alone.
5. Keep H1 and M1 separate. Use chronological train/validation, expanding walk-forward, time-matched no-signal and random-entry controls, plus a single untouched final holdout. Parameter selection stays in train/validation.

## Run outcome
This follow-up verifies repository source/dependency status and confirms the current BTC daily archive filename is listed. It does not retrieve the compressed dataset. No market replay, conditional markout, backtest, walk-forward result, holdout result, or PnL was computed. No strategy has demonstrated positive net expectancy.
