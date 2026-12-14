# EVA Crypto Research — 2026-12-14

## Scope
PAPER/historical only. No live orders, funded activity, trading credentials or real-money execution.

## Artifacts audited
- Library source `eva_tick_research_1_4_flow.py` (4,755 bytes; materialized and executed locally).
- GitHub `project-2-crypto-trading/EVA_RESEARCH_LOG_2026-12-13_RUN2.md`.
- GitHub Bybit replay guard v5/v6/v7 source files and v7 identity-bound wrapper.
- Earlier Library audit `EVA_TICK_AUDIT_2026-11-26.md` and 2026-12-04/06 research logs.

## Confirmed TICK 1.4 defects reproduced locally
The module compiles and its own main routine prints its causal/data-layer checks as PASSED. That result is only its built-in smoke assertions, not a parser/feature regression suite or market backtest.

I ran direct deterministic probes against the exact materialized source:
1. Aggressor flag `"garbage"` is accepted and silently mapped to `is_buyer_maker=False` (aggressive buy).
2. Price `-1` and quantity `0` are accepted by `parse_aggtrade_row`.
3. Equal base quantities at prices 100 and 200, one aggressive buy and one aggressive sell, yield signed base flow 0 although signed quote notional should be -100. This confirms the feature is not quote-notional imbalance.
4. An intentionally unsorted trade list reports 100 as `last_price` although the later timestamp has price 300. The feature function assumes chronological input but does not validate it.

These are confirmed implementation defects. Accordingly TICK 1.4 is not valid for quote-flow hypothesis testing until fixed and covered by tests. Its built-in clean-boundary and holdout assertions are illustrative examples, not a chronological fold engine, purge/embargo implementation, position simulator or one-time holdout lock.

## Cost model audit
Default `spread_round_trip=0.0`; `round_trip=0.24%` represents 0.10% fee per side plus 0.02% slippage per side only. It is not a complete spread-inclusive execution-cost estimate. aggTrades cannot recover historical bid/ask, queue position, fill probability or executable depth.

## Replay Guard disposition
The current GitHub v7 wrapper is identity-bound to one standard topic/depth/symbol and inherits v6 -> v5. It is still bounded-depth, uses float price keys in v5, and the v7 synthetic tests were authored but not executed in this run. No exchange-capture validation or historical L2 replay was run.

## Prior results disposition
The old uptick/fixed-TP table remains invalid as proof of edge: every reported test row ended with an open position; the best target was selected after multiple target levels were exposed to the same short holdout; no walk-forward/validation or time-matched/random controls were used; spread and executable fills were not modeled. TICK 1.1's prior-price boundary leak was fixed in 1.2, but that does not repair these other issues.

## Data and market testing
No BTC/SOL historical archive was downloaded or checksum-verified in this run. No markout, strategy backtest, walk-forward PnL or final holdout was performed. No positive net expectancy is established.

## Next gate
1. Strictly parse `isBuyerMaker` as exactly true/false (or documented CSV boolean representation); reject everything else.
2. Reject non-finite or non-positive price and quantity; validate row schema and timestamp unit using explicit source/version rules.
3. Validate monotonic timestamps and aggregate-trade IDs; define duplicate handling; never infer last price from an unsorted list.
4. Add signed quote notional `sum(side * price * qty)` as a separate feature from signed base quantity; compute quote imbalance with a defined denominator.
5. Require explicit spread and slippage assumptions; report each cost component separately and run higher-cost stress.
6. Build true chronological walk-forward folds with purging of labels crossing boundaries, fresh simulator state per test fold, forced liquidation within each fold, validation-only parameter selection, and a one-use final holdout.
7. Acquire checksum-verified BTCUSDT/SOLUSDT historical trades; publish time coverage, ID continuity, duplicates, malformed rows and gaps before computing any conditional markouts.
8. Compare mean-reversion, selective flow/volatility momentum and combined sparse signals against time-matched no-signal, random-entry, price-only and buy/hold controls.

## Conclusion
The TICK 1.4 smoke script passes its own assertions, but direct probes reproduce four material data/feature defects. It must not be used to rank candidate strategies. No strategy has demonstrated positive net out-of-sample expectancy.
