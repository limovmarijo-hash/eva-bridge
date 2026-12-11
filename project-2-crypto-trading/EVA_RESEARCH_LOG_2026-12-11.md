# EVA Crypto Research Log — 2026-12-11

## Objective
PAPER-only strategy discovery. No live orders, funded accounts, API secrets, or spending. Strategy discovery remains primary.

## Prior-artifact audit completed
Inspected:
- Library research records for 2026-11-28 through 2026-12-10, including the 2026-12-10 follow-up;
- GitHub `eva_bybit_book_replay_guard_v5.py`, `v6.py`, `test_v6.py`;
- GitHub `eva_binance_quote_flow_features_v1.py`.

No prior PnL result was rerun or promoted.

### Confirmed code/deployment constraints
1. v6 is a narrow subclass patch over v5, not a standalone module. It imports `eva_bybit_book_replay_guard_v5`; deployments must include the exact v5 dependency. This dependency was verified by reading both files.
2. v5 retains only `max_levels` (default 50) after delta updates. It is bounded-depth, not full-depth. Any depth imbalance/impact feature is conditional on this retained band and must not be described as whole-book liquidity.
3. v5 stores price levels as binary floating-point dictionary keys. This is potentially unsafe for exact tick identity if archives contain decimal strings with inconsistent precision. Before accepting production archive data, price keys should be represented as integer ticks (using the instrument tick size) or canonical decimal values. No patch was made in this run.
4. v6's duplicate-level rejection is a narrow defensive rule. Its tests are authored but were not executed in this run. No claim of v6 test success is made.
5. TICK 1.4 remains a Binance parsing/flow harness, not a historical replay engine; its signed-flow feature is base-quantity imbalance rather than signed quote notional. The separate quote-flow module is a more appropriate starting point but has not been validated on exchange archive files.
6. Historical TICK positive target rows remain invalid as edge evidence due to exposed target sweeps on a short holdout, open end-of-test positions, missing executable spread/queue/latency modeling and inadequate walk-forward isolation. MICRO MOVEMENT remains a live collector, not a historical causal replay. KYOpion/public copy observations are not proof of persistent transferable performance.

## New source-grounded research finding: maker fill probability vs post-fill return
Reviewed Albers, Cucuringu, Howison and Shestopaloff, *The Market Maker's Dilemma: Navigating the Fill Probability vs. Post-Fill Returns Trade-Off* (SSRN 5074873; posted 2025-02-12, revised 2025-11-22). The paper reports a live Binance BTC perpetual experiment with 232,897 minimum-size maker orders over one week. It documents a negative relationship between maker fill likelihood and post-fill returns and studies contrarian-at-touch reversal conditions.

Evidence classification:
- **Verified from the paper abstract/metadata:** the experiment, instrument, sample count and reported fill-probability/post-fill-return trade-off.
- **Plausible inference:** passive fills are selected by market conditions; a queue-aware maker strategy must jointly model fill probability and post-fill markout, and a simple “earn the spread” assumption is invalid.
- **Not established:** that the paper's reversal strategy is robustly profitable for EVA, transfers to SOL, or remains profitable after our fees, latency, queue position and capital constraints. No paper-specific performance claim beyond the reported abstract is adopted.

This changes the maker research design. Keep two separate experiments:
A. **Taker directional H1:** aggressive signed quote flow + book imbalance/microprice + spread/depth/volatility filters; test conditional forward markouts first.
B. **Passive maker M1:** quote-at-touch or one-tick-back only under predeclared conditions; estimate fill probability and post-fill markout jointly; cancel/replace latency and queue ahead must be modeled. Test contrarian-at-touch as a distinct hypothesis, not as a tweak to H1.

M1 promotion gate: positive net expectancy after maker fees/rebates only when verified, queue-aware fill simulation, adverse-selection markouts, missed-fill opportunity cost, cancel latency and inventory risk are included. A maker order that would not fill must not be counted as a trade.

## Data-access attempt and exact limitation
Attempted HTTP HEAD checks for four candidate official public Bybit daily archive objects for 2026-12-09:
- linear trades BTCUSDT and SOLUSDT;
- spot trades BTCUSDT and SOLUSDT.

All four failed before an HTTP response with `Temporary failure in name resolution` (`Errno -3`). Therefore no archive object was downloaded. No status code, content length, checksum, gzip CRC, schema, row count, coverage, duplicate/gap report or replay is available. This is an environment DNS/network limitation, not evidence that the files do not exist.

Official Bybit recent-trade docs say archived historical trades can be downloaded from the website and document taker side, execution ID, trade time and cross-sequence: https://bybit-exchange.github.io/docs/v5/market/recent-trade . This does not establish synchronized historical L2 event availability.

## Execution realism evidence rechecked
The 2025 study *The good, the bad, and latency: exploratory trading on Bybit and Binance* reports empirical discrepancies between expected and realized outcomes, correlated with volatility, latency and LOB liquidity; it finds adverse selection for taker execution and non-fill risk for marketable limit orders. Source: https://doi.org/10.1080/14697688.2025.2515933 .
Implication: do not price fills at the stale displayed quote/mid. A trade-only archive can support trade-flow and forward-markout analysis, but cannot establish queue position or executable L2 fills.

## Next falsification sequence
1. When DNS/data access is available, retrieve one small official Bybit daily trade archive per symbol and product; record exact URL, bytes, SHA-256, gzip CRC, header/schema, UTC min/max, row count, duplicate IDs, timestamp/sequence monotonicity and missing intervals.
2. Validate the separate quote-flow parser against actual raw rows before feature analysis.
3. If no exchange-authenticated historical L2 event archive can be verified for the same UTC interval, run only a clearly labeled trade-only conditional-markout study. Do not infer spread, depth, queue or fills.
4. If synchronized L2 is verified, validate book replay against raw snapshot/delta protocol, exact tick identity and known snapshots before any PnL simulation.
5. Pre-register H1 and M1 separately; use chronological train/validation/walk-forward and untouched final holdout. Include taker fee + half-spread/slippage, and a distinct maker queue/fill/adverse-selection model.

## Run outcome
Concrete work completed: prior code/dependency/depth audit, one professional microstructure paper reviewed and translated into a separate maker hypothesis, and four official archive URL reachability checks attempted.

No dataset was retrieved; no market replay, markout, backtest, walk-forward, holdout, or PnL was computed. No strategy has passed net-of-costs out-of-sample and forward PAPER validation. No profitability claim.
