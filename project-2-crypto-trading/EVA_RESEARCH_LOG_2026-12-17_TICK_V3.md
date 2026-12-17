# EVA Crypto Research Log — 2026-12-17 (TICK quote-flow v3 audit)

## Scope
PAPER/historical research only. No live trading, funded activity, exchange trading credentials, or orders.

## Re-audit of current repository artifacts
Fetched current default-branch files and verified blob SHAs:
- `eva_tick_quote_flow_v2.py`: `9febd224efdef7b869e3b510ce79e6481ad45f94`
- `test_eva_tick_quote_flow_v2.py`: `6c38b6860a7dc9f1ace645059a4eee1e4a3a1216`
- `PROJECT2_CONTEXT.md`: `afa7179c7fe3a48f15d757dc77f9942bed48df4a`
- prior daily log `EVA_RESEARCH_LOG_2026-12-17.md`: `916b6783ffde84c7643ade5caf18af2589d634e1`

The prior daily log is a separate earlier checkpoint about funding-mark provenance. This entry adds a distinct TICK quote-flow software audit; neither is a market backtest.

### Confirmed v2 limitations
1. The frozen dataclass `Trade` has no `__post_init__`, so callers can bypass CSV validation by constructing objects directly with negative/zero/non-finite prices or quantities, or non-boolean `buyer_maker`.
2. `signed_quote_flow()` calls `validate_order(trades)` on the entire supplied sequence before selecting the as-of window. A future tail can therefore affect an earlier feature query (for example, a later out-of-order row can make an earlier as-of calculation fail). Future rows are not included arithmetically, but the query is not isolated from future-tail validity.
3. The tape object carries no symbol/venue identity. A caller could accidentally combine BTC and SOL rows without the feature layer detecting it.

These are software/data-contract defects, not evidence that any market signal has or lacks predictive power.

## New v3 implementation
Added `eva_tick_quote_flow_v3.py` and `test_eva_tick_quote_flow_v3.py`.
- Trade construction itself enforces nonnegative integer aggregate ID, positive integer microsecond timestamp, strict boolean aggressor flag, and finite positive Decimal price/quantity.
- `ValidatedTradeTape` is an immutable tuple-backed ingestion boundary with mandatory symbol and venue identity; it validates chronological timestamps and strictly increasing aggregate IDs once when the tape is created.
- As-of feature queries use binary search and include only events with timestamp <= decision timestamp; the caller must model the decision as occurring after the last included event is observable.
- Signed quote notional uses Decimal arithmetic.
- No execution, fill, strategy, or portfolio code is included.

## Local verification performed
Executed from `/tmp/eva17`:
- `python -m unittest -v`: 7 tests passed.
- `python -m py_compile eva_tick_quote_flow_v3.py test_eva_tick_quote_flow_v3.py`: passed.

Tests cover quote-notional sign, direct-constructor validation, exclusion of future events from the feature window, rejection of a malformed chronological tape at ingestion, duplicate IDs, required symbol/venue, and ms/us normalization. These are deterministic synthetic software tests only.

## Market-data and strategy status
No raw BTCUSDT or SOLUSDT historical archive was obtained in this run. No ZIP checksum was verified, no market sample count or time coverage was established, and no conditional markout, mean-reversion, momentum, walk-forward, random-entry, buy/hold, or PAPER PnL test was performed. Therefore no new market result or profitability claim is made.

Existing uptick/fixed-TP results remain excluded from evidence of edge: prior notes document boundary-state/open-position and multiple-target holdout issues, plus incomplete spread/queue/latency modelling. TICK 1.4 remains a helper/smoke layer, not a complete backtest engine. aggTrades alone has no historical bid/ask, queue position, or guaranteed execution.

## Next gate
1. Obtain checksum-verified, symbol-separated BTC and SOL data with coverage manifests.
2. If using aggTrades alone, restrict conclusions to trade-flow/price markouts; do not claim executable PnL.
3. For executable PAPER simulation, require synchronized historical L2 or bid/ask, event-time sequence validation, latency and pessimistic fill assumptions.
4. Pre-register rare-event mean-reversion and high-aggressor-flow momentum hypotheses; select parameters only on train/validation.
5. Use expanding walk-forward, independent flat state per fold, time-matched no-signal and random-entry controls, and buy/hold baseline.
6. Keep final holdout locked for one confirmation after all choices are frozen.
7. Model at least 0.24% round-trip costs plus explicit spread sensitivity; 0.24% is not spread-inclusive when spread is unobserved.

## Conclusion
A concrete software integrity improvement is implemented and locally tested. No market data or trading edge was established. PAPER/historical only.
