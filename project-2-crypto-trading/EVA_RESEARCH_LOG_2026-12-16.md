# EVA Crypto Research Log — 2026-12-16

## Scope
PAPER/historical only. No live orders, funded activity, trading API keys, or real-money execution.

## Prior-artifact audit and provenance
Fetched the current GitHub files:
- `project-2-crypto-trading/PROJECT2_CONTEXT.md` (blob SHA `7f1ce11cb0d7e8454298d23cfdff23758b2c056b`)
- `project-2-crypto-trading/eva_tick_quote_flow_v2.py` (blob SHA `9febd224efdef7b869e3b510ce79e6481ad45f94`)
- `project-2-crypto-trading/test_eva_tick_quote_flow_v2.py` (blob SHA `6c38b6860a7dc9f1ace645059a4eee1e4a3a1216`)
- `project-2-crypto-trading/EVA_RESEARCH_LOG_2026-12-15_AUDIT.md` (blob SHA `66fd26732fd3c690e882428fa1c6cba19adcc9fe`)

Fetched the exact TICK 1.4 artifact from the Library (file ID `file_00000000b56c81f59971d98d126b55a3`, 4,755 bytes). It is not in the current GitHub Project 2 directory. Its prior four parser/feature defects and the toy nature of its boundary/selection assertions remain confirmed by the saved 2026-12-15 audit.

## New v2 code-review findings
The v2 parser improves the 1.4 path materially: Decimal arithmetic, strict buyer-maker literals, positive finite price/quantity, nonnegative aggregate ID, normalized ms/us timestamps, chronological/ID ordering, signed quote notional, and an inclusive as-of window.

A further source-level review found two residual design risks:

1. **Future-suffix validation in an as-of feature call.** `signed_quote_flow(trades, end_ts_us, lookback_us)` calls `validate_order(trades)` on the entire supplied sequence before selecting events at or before `end_ts_us`. Thus a future suffix is inspected by a feature computation nominally defined at time t. Its values do not enter the arithmetic, but malformed/reordered future rows can change whether the feature at t is returned. Safer contract: validate a complete immutable file once at ingestion, then pass only the prefix through t (or validate only the prefix through t in an as-of helper). Add a regression proving that appending any future suffix cannot change the feature result at t.
2. **Dataclass construction bypasses parser invariants.** `Trade` is publicly constructible, while `validate_order` checks only adjacent timestamp and aggregate-ID ordering. A caller can construct a Trade directly with a negative/non-finite price or quantity, a non-boolean `buyer_maker`, or malformed numeric types and pass it to `signed_quote_flow`. The current parser blocks these for CSV rows, but the feature API itself does not enforce the invariant. Add a validated constructor/`__post_init__` or validate every Trade before feature calculation, and test direct construction.

A related operational constraint: aggTrade rows do not carry the symbol. BTC and SOL files must remain separately keyed by externally verified dataset metadata; never concatenate symbols into one flow sequence. The current Trade object cannot detect cross-symbol mixing by itself.

These are code-review findings, not new market-data results. I did not claim to execute the GitHub test module in this run.

## Data-source check
Fresh official-source search reconfirmed:
- Binance public Spot aggTrades archives contain aggregate trade ID, price, quantity, timestamp, buyer-maker flag and best-match flag; Spot timestamps from 2025-01-01 are microseconds. The public-data repository documents daily/monthly archives and SHA-256 checksum files.
- Binance documents public market-data-only endpoints at `data-api.binance.vision`.
- Bybit's recent-public-trades documentation says historical trade archives can be downloaded separately and exposes taker side, symbol, execution ID and millisecond timestamp.

Links:
- https://github.com/binance/binance-public-data
- https://github.com/binance/binance-spot-api-docs/blob/master/faqs/market_data_only.md
- https://bybit-exchange.github.io/docs/v5/market/recent-trade

A direct archive open for a specific Binance daily BTCUSDT ZIP was inaccessible from the available web route. No ZIP or checksum was downloaded in this run; therefore no coverage audit, trade count, conditional markout, or backtest is claimed.

## Strategy status
No market experiment was run. No BTC/SOL historical dataset was checksum-verified. No train/validation folds, walk-forward PnL, time-aligned controls, PAPER execution replay, or final holdout result were computed.

Old uptick/fixed-TP rows remain exploratory and invalid as proof of edge: short sample, multiple TP thresholds exposed to the same holdout, all test rows ended with an open position, and no full walk-forward/locked-holdout process. TICK 1.4's signed base-quantity feature is not signed quote notional. v2's parser improvements do not establish strategy profitability.

## Next gate
1. Add the two v2 regression tests above and enforce symbol-scoped datasets.
2. Obtain actual BTCUSDT and SOLUSDT archives plus published SHA-256 files; verify exact byte checksums, schema, timestamp units, ID monotonicity, gaps, duplicate rows and actual covered interval.
3. Build causal 1m/event features and forward markouts for (a) extreme-move mean reversion and (b) selective aggressive quote-flow momentum. No parameter tuning on final holdout.
4. Compare with time-aligned no-signal, deterministic random-entry, price-only momentum/mean-reversion and buy/hold controls.
5. Use chronological train/validation and expanding walk-forward; test account starts flat, with cash, position, pending orders, fees and simulator state reset. Purge overlapping outcome horizons at fold boundaries.
6. Model fee 0.10% each side + slippage 0.02% each side (=0.24% before spread), then add measured/conservative spread and higher-cost stress. aggTrades alone has no historical bid/ask, queue position, latency, depth or guaranteed fillability.

## Decision
No candidate is promoted. The next meaningful milestone is a checksum-verified BTC/SOL sample and a first descriptive conditional-markout table—not another claim of profitability.


## Additional funding-ledger audit (same research date)
Inspected `eva_settled_funding_ledger_v1.py` and its seven-test suite. Found a limitation: v1 accepts one notional and one position sign per venue rather than per venue-symbol-settlement event. It validates `mark_price` and `interval_hours` but does not use either in the cashflow calculation. Therefore it is only correct when callers have already supplied the exact USD notional and direction for each event; it is not a contract-position ledger and cannot safely represent different BTC/SOL sizes on one venue.

Added separate `eva_settled_funding_ledger_v2.py` and `test_eva_settled_funding_ledger_v2.py`. Each linear-contract event carries its own venue, symbol, settlement timestamp, funding rate, mark, side and base quantity; cashflow is `-side * quantity_base * mark_price * funding_rate`. Different venues/symbols/times remain separate. Basis PnL, collateral, liquidation and execution costs remain outside this primitive.

Executed the new local deterministic suite: 9/9 passed; `py_compile` passed. This validates the arithmetic and input guards only, not exchange integration or profitability. No raw funding records or synchronized bid/ask/basis histories were obtained; no F1 replay or PnL was computed. The next F1 gate remains real per-venue funding histories, instrument specifications, settlement marks and executable quote histories, followed by basis and four-leg execution simulation.
