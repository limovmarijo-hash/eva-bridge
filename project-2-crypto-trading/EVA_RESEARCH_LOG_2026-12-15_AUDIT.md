# EVA Crypto Research Log — 2026-12-15 (audit and parser correction)

## Repository provenance checked
The public Project 2 directory was enumerated from GitHub main. It contains `eva_binance_quote_flow_features_v1.py`, its test file, the v5/v6/v7 Bybit replay guard files, and dated logs. The exact `eva_tick_research_1_4_flow.py` file is not in this GitHub directory; it exists in the Library as file ID `file_00000000b56c81f59971d98d126b55a3` (4,755 bytes). The earlier audit must therefore cite the Library artifact, not imply it was fetched from GitHub.

## Reproducible audit of TICK 1.4
Materialized the exact Library artifact and ran:
- `python -m py_compile eva_tick_research_1_4_flow.py` — passed.
- `python eva_tick_research_1_4_flow.py` — passed its two demonstration guards.
- Four targeted adversarial probes — all four demonstrated acceptance/wrong behavior:
  1. `isBuyerMaker="yes"` is accepted and interpreted as False/aggressive buy.
  2. Negative price is accepted.
  3. Zero quantity is accepted.
  4. Unsorted input is accepted; `last_price` is taken from the last list element, not necessarily the latest event.
- A fifth semantic probe shows the old signed base-quantity imbalance can be zero while signed quote notional is materially negative (1 unit bought at 100 and 1 sold at 200 => base imbalance 0, quote flow -100).

These are confirmed implementation defects. Consequently, any feature/backtest output that used malformed records or treated base-quantity imbalance as quote notional is invalid for signed quote-flow conclusions. This does not by itself invalidate unrelated price-only historical results.

## Boundary and model audit
TICK 1.4 `assert_clean_test_boundary()` is a toy local assertion; it does not call the real simulator or reset cash, quantity, open orders, fees, or pending exits. `validate_parameter_selection()` is also a toy assertion; it is not wired to a chronological fold engine and cannot prove that validation was selected without test contamination. The artifact has no actual walk-forward runner, no full train/test account replay, no control sampler, and no dataset ingestion/checksum verification. Thus its "causal harness" description overstates what it verifies. The old v1.1 boundary leak remains confirmed in PROJECT2_CONTEXT; v1.0/v1.1 and any contaminated boundary results remain excluded. v1.2/v1.3 local boundary tests previously passed as recorded, but those artifacts are not in the current public Project 2 directory for independent fresh execution.

## Corrective artifact
Added `eva_tick_quote_flow_v2.py` and `test_eva_tick_quote_flow_v2.py`.
- strict buyer-maker flag parsing;
- finite positive Decimal price and quantity;
- nonnegative aggregate ID;
- millisecond/microsecond timestamp normalization;
- chronological timestamp and strictly increasing aggregate-ID validation;
- signed quote notional and quote imbalance, not signed base quantity;
- inclusive causal window ending at supplied event time, excluding future events.

Local verification in this run:
- `py_compile` passed for both new files.
- Six deterministic unit tests passed.
These tests establish parser/feature invariants only. They are not exchange-data integration tests, a backtest, a walk-forward result, or evidence of profit.

## Data and strategy status
No raw historical BTC/SOL market archive was acquired or checksum-verified in this run. No market backtest, sample count, OOS result, or PAPER execution replay is claimed. aggTrades still lacks historical bid/ask, queue position, and actual fillability; spread/slippage require separate conservative assumptions or synchronized L2 data.

Old uptick/fixed-TP findings remain exploratory and are not proof of edge. The next valid research stage still requires actual dataset coverage audit, a real simulator with flat test-start state (cash/position/orders/fees/indicators reset or explicitly warmed only with past data), timestamp-purged folds, train/validation-only parameter choice, expanding walk-forward, time-matched no-signal/random-entry and buy/hold controls, and a single untouched final holdout. Minimum cost floor remains 0.24% round trip before any additional measured spread; run higher-cost sensitivity.

## Safety
PAPER/historical only. No live orders, funded activity, or trading API secrets.
