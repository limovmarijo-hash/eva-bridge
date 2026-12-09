# EVA Crypto Research Log — 2026-12-09

## Scope and safety
PAPER-only research. No live orders, funded activity, trading credentials, or spending.

## Prior-artifact inspection
Read the 2026-12-07 Library log, 2026-12-08 GitHub log, Library TICK 1.1/1.2/1.4 source, the 2026-11-26 TICK audit, and current GitHub Bybit v3 guard, v4 guard/tests, replay adapter v2, and Project 2 context. The current public GitHub Project 2 branch is ahead of some Library copies; use exact committed source when referring to v3/v4.

### Confirmed TICK 1.4 correction
The 1.4 file's documentation says quantity and buyer-maker are preserved, but its feature calculation is signed base quantity: signed=sum(qty*aggressor_sign), total=sum(qty). It does not calculate quote notional (price*qty). This is a genuine distinction when prices vary and means its feature must not be labelled signed quote-volume imbalance. The Bybit adapter v2 already computes signed quote notional correctly from size*price and taker side; do not conflate the two implementations.

Additional 1.4 limitations remain:
- CostModel.spread_round_trip defaults to zero; its displayed 0.24% is fees plus assumed slippage, not an observed spread-inclusive cost.
- The toy boundary and parameter-selection assertions do not enforce an actual integrated simulator or locked holdout.
- Parser silently treats any buyer-maker token other than literal true as false.
- Feature helper assumes ordered input and uses inclusive end timestamp; a decision must occur after the final included event is observable.
- No archive downloader/checksum audit, replay, execution model, walk-forward, controls, or market-result engine is present.

## Concrete work completed
Added a separate non-destructive Binance Spot helper: eva_binance_quote_flow_features_v1.py and test_eva_binance_quote_flow_features_v1.py.
It parses aggTrade aggregate ID, price, base quantity, timestamp and buyer-maker flag; normalizes millisecond/microsecond epoch values; rejects malformed aggressor flags and non-finite/non-positive price/quantity; computes signed quote notional and quote imbalance; checks chronological timestamp order and strictly increasing aggregate IDs; and excludes events later than the decision timestamp.
Local deterministic unit suite: 6/6 passed. These are parser/feature invariants only. One initial test expectation was corrected because its timestamp excluded the second event; the final six-test suite passed. No exchange sample was used.

## Research evidence reviewed
1. Pindza (2026), Frontiers in Blockchain, published 11 June 2026, DOI 10.3389/fbloc.2026.1811716. The paper reports 3,417,972 one-minute Binance observations across six assets, spot and perpetual markets, Aug 2025-Feb 2026. It finds statistical information in microstructure features but severe overfit in flexible boosted models and deeply negative net Sharpe for its 5-minute, high-turnover strategies after VIP-0 fees and spread proxy. It reports stronger same-asset spot/perpetual transfer than cross-asset transfer. Limitations include range-based spread proxy rather than full L2, one venue, and omission of queue, funding, borrow and latency. This is a strong reason to demote generic five-minute directional OFI, not proof that all lower-turnover or cross-venue strategies fail. Source: https://www.frontiersin.org/journals/blockchain/articles/10.3389/fbloc.2026.1811716/full
2. Tinic, Sensoy, Akyildirim & Corbet (2023), Adverse selection in cryptocurrency markets, Journal of Financial Research 46(2), 497-546, DOI 10.1111/jfir.12317. Using Bitfinex order/trade data, the study reports statistically significant adverse-selection costs for major crypto assets; average adverse-selection cost is about 10% of estimated effective spread and predicts intraday volatility, liquidity, toxicity and returns. This supports modelling maker fills as exposed to informed flow rather than assuming every passive fill earns the spread. Source: https://doi.org/10.1111/jfir.12317

## Research decision
- Keep the 5-minute H1 family as a falsification/control, not a leading strategy.
- Preserve the distinction between base-quantity imbalance and quote-notional imbalance.
- Next data gate: obtain a bounded, checksum-verifiable BTCUSDT and SOLUSDT archive; document exact UTC coverage and missing files; do not infer historical event-complete L2 from snapshot/trade documentation.
- If only trades plus sparse snapshots are available, run a separately labelled snapshot-only conditional markout analysis with age/staleness strata.
- Prioritize lower-turnover same-asset spot/perpetual basis and cross-venue lead/lag hypotheses, but only after synchronized real data and funding/fee/latency modelling.
- For market making, estimate adverse selection and actual fill probability; no mid-price maker fills.

## Status
No real market data was downloaded and no PnL/backtest was run today. The new helper is a code-quality increment, not a strategy result. No strategy has passed net-of-costs out-of-sample and forward PAPER validation.