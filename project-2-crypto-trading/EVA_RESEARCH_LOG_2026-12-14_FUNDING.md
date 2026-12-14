# EVA Crypto Research Log — 2026-12-14 (funding-cost gate)

## Prior-artifact audit
Read the current GitHub `EVA_RESEARCH_LOG_2026-12-14.md`, `PROJECT2_CONTEXT.md`, Bybit guard v7 and its tests. The Library audit and TICK history remain consistent: TICK 1.0/1.1 positive rows are invalid as edge evidence; v1.1 had a boundary state leak, v1.2 corrected part of it, but the short holdout, open positions, no spread/queue model and multiple-target selection remain fatal. TICK 1.4 is explicitly not a valid quote-flow harness: malformed aggressor flags, non-positive values, unsorted rows and base-quantity-vs-quote-notional defects were directly reproduced in the prior 14-Dec audit.

Guard v7 is only an identity wrapper over v6 -> v5. It checks topic/symbol binding, but it does not solve inherited float price keys or bounded-depth limitations. Its seven tests were authored, not executed. No exchange capture or replay validation exists.

## New concrete work
Added `eva_funding_carry_break_even_v1.py` and `test_eva_funding_carry_break_even_v1.py`. This small independent calculator makes the four-fill cost burden explicit for equal-notional, two-venue perpetual carry: entry and exit on both venues. It accepts per-fill cost in bps, where fee + spread + impact/slippage must be included exactly once. It calculates round-trip USD costs, realized funding received per 8-hour interval, break-even holding intervals, and the required average settled spread for a specified holding duration. It does not model basis PnL, margin/collateral risk, funding forecast error, partial fills, borrow/custody or liquidation; it is a screening gate only.

The five deterministic tests cover liquid/illiquid cost examples, break-even thresholds, time-varying settled spreads and invalid inputs. Test source has been committed; this automation environment did not execute Python, so the tests are not claimed as passed.

## New evidence and correction to F1 assumptions
The 20-Jan-2026 MDPI paper *The Two-Tiered Structure of Cryptocurrency Funding Rate Markets* reports 35.7m one-minute observations across 26 venues/749 symbols over only 8–15 Nov 2025. It reports 17.1% of observations with normalized funding spreads >=20 bps, but this is dominated by cross-venue and often illiquid/unusual instruments; its portfolio screen uses 20 top opportunities and $10k per venue. The paper's own execution assumptions are 5 bps taker fee per fill and 10 bps slippage per fill for liquid pairs, or 50 bps slippage per fill for illiquid pairs. It finds 8/20 positive net, 12/20 negative; average Sharpe -7.40, and 95% of portfolios exhibit spread-reversal patterns. Critically, it states that a 20 bp/8h spread on $10k earns $20 per 8h. At 15 bp total cost per fill x four fills, costs are $60 and break-even is 3 intervals (24h); at 55 bp per fill, costs are $220 and break-even is 11 intervals (88h). The paper's reported $220 cost example therefore corresponds to the illiquid slippage assumption, not the liquid case. This distinction must be retained in F1 cost sensitivity.

A newer 23-Apr-2026 rolling-window follow-up uses 9.1m hourly observations across 26 exchanges/812 symbols from 14-Nov-2025 to 13-Jan-2026. It reports mean cross-venue spread ~15.4 bps, significant time variation and structural instability; it is a funding-market dynamics study, not proof of executable F1 PnL. A separate recent SSRN preprint (posted 20-Nov-2026) reports median absolute funding spread 0.45 bp/8h and 99th percentile 2.99 bp on a different 8-contract sample (Gate, Hyperliquid, Pacifica, May-Nov 2026). This starkly conflicts with interpreting broad cross-sectional >20 bp outliers as a typical BTC/SOL CEX opportunity. Treat venue/sample definitions as non-comparable until raw contract-level observations are inspected; do not transfer the 20 bp prevalence statistic to BTC/SOL.

## F1 decision
F1 is narrowed to BTCUSDT and SOLUSDT matched perpetuals first. Candidate signal must use *forecastable settled funding differential*, not a displayed current/instantaneous quote. Entry requires:
1. both venues support the same linear contract and settlement schedule is normalized correctly;
2. expected funding advantage over the planned holding horizon exceeds four-fill fees + spread/impact/slippage + basis-risk buffer;
3. both legs can be filled within a bounded latency window; otherwise unwind the unmatched leg in PAPER accounting;
4. funding sign/position direction is explicitly mapped per venue;
5. exit includes funding spread reversal, basis divergence, margin/liquidation buffer, and a maximum holding horizon.
No leverage return or APY extrapolation from a short-lived quote is permitted.

## Evidence classes
- Verified paper-reported facts: the sample definitions, reported summary statistics and assumed transaction-cost parameters above (subject to independent replication).
- Plausible inference: large cross-sectional funding spreads are often compensation for venue, liquidity, collateral and basis risk rather than free arbitrage.
- Unproven: any persistent, executable positive net carry on BTCUSDT/SOLUSDT between specific venues.

## Data status
No raw exchange funding history, order books or trades were downloaded in this run. No BTC/SOL data coverage, gaps, basis markouts, backtest, walk-forward or PnL is claimed. No market strategy is promoted.

## Next falsification gate
Build a matched timestamp panel of *settled* funding payments and executable bid/ask for BTC/SOL across Binance, Bybit and Hyperliquid. Require at least 6 months coverage with documented missingness, contract metadata, fee tiers, settlement timestamps, mark/index prices and basis. Compute historical funding-only accrual and paired entry/exit costs without look-ahead; reject any pair whose lower confidence bound of net carry is <=0 after 1.5x cost stress or whose basis drawdown/margin risk dominates funding income. Keep F1 separate from H1/M1.
