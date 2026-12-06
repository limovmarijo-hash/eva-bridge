# EVA TICK RESEARCH — 1.4 source audit (2026-12-06)

## Scope and reproducibility
Inspected the exact Library artifact `eva_tick_research_1_4_flow.py` (4,755 bytes; materialized from Library file id `file_00000000b56c81f59971d98d126b55a3`, version 1). This audit is of that source file only; it does not establish that the same bytes are installed in the user's Windows repository.

Execution environment for this audit: hosted Python 3.13. `python -m py_compile /mnt/data/files/eva_tick_research_1_4_flow.py` passed. A first dynamic-import attempt failed because the audit harness had not inserted the module into `sys.modules`; this was a harness error, not a syntax failure. After correcting the harness, adversarial behavior checks ran against the module.

No historical market dataset was available or loaded in this run. No backtest, PnL, expectancy, sample count, walk-forward result, or holdout result is claimed.

## Confirmed defects in 1.4

1. **Malformed aggressor flag accepted.** `parse_aggtrade_row` maps every string other than literal `true` to `False`. A row with `garbage` in the buyer-maker field was accepted as `is_buyer_maker=False`, falsely labeling it aggressive buying.
2. **Invalid numeric trade values accepted.** A row with quantity `-2` was accepted. Price/quantity positivity and finite-number checks are absent; NaN/Inf are not explicitly rejected.
3. **Feature result depends on input order.** `signed_flow_features` uses `window[-1].price` as `last_price` without sorting or asserting timestamp order. An intentionally unsorted two-trade input ending at timestamp 200 returned the price from timestamp 100. This can corrupt price-based features if upstream ordering is not guaranteed and validated.
4. **The boundary test is a stub, not a simulator reset test.** `assert_clean_test_boundary()` creates a local `previous_price=None` and checks a Boolean expression. It accepts no simulator/account/position state and does not test cash, inventory, pending orders, rolling features, or trade history. It cannot prove a real fold starts flat and independently funded.
5. **The parameter-selection test is a demonstration, not an integrated protocol.** `validate_parameter_selection()` checks a supplied dictionary and requires `holdout_score is None`; no split generation, fold lifecycle, selection procedure, or holdout access control exists in this file.
6. **Default cost model still omits spread.** `CostModel()` sets `spread_round_trip=0.0`; its computed 0.24% is 0.20% fee + 0.04% slippage, with zero spread. It is not a spread-inclusive conservative cost estimate. A positive explicit spread assumption or executable historical quote model is still required.
7. **Timestamp normalization is heuristic and unguarded.** It infers units from magnitude but does not validate instrument/date consistency or reject mixed-unit files. It also does not verify monotonic timestamps/aggregate IDs, duplicates, gaps, or checksums.
8. **No replay/backtest engine.** The file has no position lifecycle, entry/exit fill model, time stop, stop-loss, order-book replay, controls, walk-forward folds, or final holdout runner.

## Adversarial checks executed
- `py_compile`: PASS.
- malformed buyer-maker value rejection: FAIL (bad value accepted as False).
- negative quantity rejection: FAIL (negative quantity accepted).
- latest-price selection on unsorted input: FAIL (returned 101 from t=100 rather than 102 from t=200).
- explicit nonzero spread in default model: FAIL (default spread 0; round_trip property 0.24%).
- integrated clean-account boundary test: NOT IMPLEMENTED; current helper is only a local sentinel assertion.

## Consequence for prior results
The prior 1.0/1.2 results remain exploratory and invalid as evidence of edge for the reasons in `EVA_TICK_AUDIT_2026-11-26.md`: multiple TP values exposed on the same short holdout, all test runs ended with open positions, no validation/walk-forward protocol, and no complete execution-cost model. The 1.4 helper checks do not repair those historical results and do not establish a valid backtest harness.

## Required next engineering gate
Do not rank strategies or open the final holdout until all of these are implemented and covered by tests:
- strict schema validation: buyer-maker exactly true/false; finite positive price and quantity; valid IDs and timestamps;
- per-file unit declaration/validation, timestamp and aggregate-ID monotonicity, duplicate/gap reporting, and checksum verification;
- feature pipeline that sorts or fail-closes on out-of-order data, with explicit event-time causality and strictly future outcome windows;
- simulator factory/reset test proving cash, position, pending orders, rolling state and trade history are fresh for each fold;
- explicit spread, fees, slippage and latency/fill assumptions; do not silently default spread to zero;
- time-bounded exits so every trade closes; report realized closed-trade expectancy separately from terminal marked equity;
- chronological train/validation plus expanding walk-forward; parameter choice only inside each training/validation window; one locked final holdout with an access log;
- matched no-signal, deterministic random-entry, price-only momentum/mean-reversion, and buy/hold controls;
- separate BTC/SOL results and cost stress above the 0.24% baseline.

## Safety
PAPER/historical only. No API keys, funded accounts, live orders, or trading actions.
