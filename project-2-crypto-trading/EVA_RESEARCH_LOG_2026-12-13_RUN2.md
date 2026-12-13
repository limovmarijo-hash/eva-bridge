# EVA Crypto Research — 2026-12-13 run 2

## Scope
PAPER/historical only. No live orders, funds, trading credentials or API keys. Prior results were not treated as evidence of edge.

## Evidence retrieved this run
- Fetched current GitHub v7 replay guard (blob 9f6308fa4113b0668d9f202e355fc89b5d6d0511) and its tests (blob a94cbfa374c655e15d26e3e99a63a660eda09973).
- Fetched v6 (blob 46bd95643827f3af2c379dcd604985aa8af03227) and v5 (blob 661d6fd24019dfcd0b42f1b1d7dd0cf94fe30d8a).
- Read the complete Library source eva_tick_research_1_4_flow.py and the 2026-12-04, 12-06 and 12-13 research logs.

## Confirmed audit findings

### TICK 1.4 is not a valid quote-flow engine yet
The exact source confirms:
1. Trade.signed_qty and signed_flow_features() use signed base quantity, not signed quote notional price * qty. Its flow feature therefore does not implement the previously specified quote-value imbalance.
2. parse_aggtrade_row() maps every buyer-maker field other than literal case-insensitive true to aggressive buyer. Invalid or missing values can silently become a valid direction instead of failing closed.
3. It does not validate positive finite price/quantity at parse time.
4. signed_flow_features() assumes input ordering: window[-1].price is called last price but is merely the final item in supplied order. There is no monotonic timestamp or duplicate-ID validation in this module.
5. The default CostModel.spread_round_trip is zero. Its displayed 0.2400% is only 0.10% fee/side + 0.02% slippage/side, before spread; it is not a complete execution-cost estimate.
6. assert_clean_test_boundary() and validate_parameter_selection() are demonstration assertions, not a fold engine, purge/embargo implementation, position simulator or one-time holdout lock.
7. No order-book replay or executable bid/ask fill model is integrated.

Therefore TICK 1.4 remains a smoke/data harness. It cannot support market-performance conclusions. Previous price-only TICK 1.0/1.1 positive rows remain invalid as evidence due to open positions, target sweep/short holdout, missing spread/queue/latency; 1.1 also had the train/test prior-price leak. 1.2/1.3 boundary reset fixes do not repair those other defects.

### Replay Guard v7
The fetched v7 wrapper binds an instance to exact standard topic orderbook.{depth}.{symbol} and payload data.s, and quarantines the book after identity failure. The seven authored tests cover snapshot identity, cross-symbol delta, topic/depth mismatch, missing topic/symbol and recovery.

v7 inherits v6 -> v5. It is not standalone; all three source modules must be present. The v7 tests are authored but were not executed in this run. No runtime test pass is claimed.

v5 still uses Python float price keys and trims state to max_levels; bounded-depth semantics must be declared. The wrapper's max_levels <= depth check does not make the retained 50 levels a complete market book. This is acceptable only as an explicitly bounded standard-book representation, not full liquidity.

## Methodological disposition
- Historical uptick/fixed-TP positive rows: invalid as evidence of edge.
- No new trade or L2 archive was downloaded or checksum-verified.
- No markout, replay, strategy backtest, walk-forward, final holdout or PnL was run.
- aggTrades alone cannot establish historical bid/ask, queue priority, fill probability or execution. A trade-only analysis must be labeled conditional trade-price markout and cannot be described as executable.

## Next implementation gate
1. Harden 1.4 parsing: strict boolean schema, finite positive price/quantity, exchange-specific timestamp schema rather than magnitude guessing, chronological ordering, duplicate trade-ID handling.
2. Compute signed quote notional and keep signed base quantity as a separate feature.
3. Require explicit spread assumption or executable quote data; report fee, spread and slippage separately. 0.24% is a stress floor before additional spread, not a complete default.
4. Build real chronological train/validation folds, purge labels crossing boundaries, fit thresholds only within train/validation, reset simulator state at every test fold, force liquidation within each fold, and prevent repeated final-holdout access.
5. Acquire a checksum-verified BTCUSDT/SOLUSDT sample with timestamp coverage and data-quality report before any conditional markout.
6. Keep mean-reversion, selective aggressive-flow momentum and maker/adverse-selection experiments separate; compare each with time-matched no-signal and random-entry controls plus buy/hold/price-only baselines.

## Conclusion
No candidate strategy has demonstrated positive net out-of-sample expectancy. The highest-value verified progress this run is a precise source-level audit identifying why TICK 1.4 cannot yet be used to measure quote-flow edge.