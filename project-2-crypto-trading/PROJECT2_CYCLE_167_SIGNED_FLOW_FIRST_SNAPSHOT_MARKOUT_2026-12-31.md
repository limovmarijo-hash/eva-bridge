# Project 2 — cycle 167: signed trade flow and first-snapshot markout

Cycle 166's exact-head public Bybit archive scans verified the trade population inside the two previously identified BTCUSDT order-book gaps. The two samples show opposite aggressor-side imbalances, so raw trade counts and volume alone are not enough to assess whether the observed flow was followed by a favorable quote move.

This cycle adds read-only diagnostics for each independent `ts` and `cts` interval:
- net aggressive size (Buy size minus Sell size);
- signed size imbalance, normalized by total Buy plus Sell size;
- first-to-last in-gap trade-price change and return in basis points;
- midpoint markout from the last in-gap trade to the first following order-book snapshot, plus a flow-aligned version using the sign of net aggressive size.

The snapshot markout is explicitly an immediate first-snapshot diagnostic, not a fixed-horizon 1s/5s/30s markout and not a strategy result. If no valid following snapshot quote is available, the report records an unavailable status rather than inventing a value. Decimal-derived ratios use a bounded high-precision local context and fixed-point serialization.

## Prior verified context (cycle 166)
Exact-head archive workflow run `52960256132` passed Python 3.10–3.14, Windows, and both archive scans. It downloaded complete public trade archives and verified byte counts against content lengths:
- 2026-12-15: 738 trades; Buy/Sell counts 233/505; Buy/Sell size 10.569/35.919 BTC; first/last trade prices 44,170.80/44,160.00.
- 2026-12-17: 43 trades; Buy/Sell counts 34/9; Buy/Sell size 0.242/0.092 BTC; first/last trade prices 45,104.00/45,107.40.
- Independent `ts` and `cts` summaries agreed on trade counts, side counts, size totals and price bounds.

These two selected outlier windows are descriptive observations only. They are not a representative sample, do not establish causal impact or a repeatable edge, and must not be used to claim positive expectancy.

## Verification required
- Exact-head Python 3.10–3.14 tests and compilation.
- Windows tests.
- Re-run both public BTCUSDT archive scans on this exact branch and inspect both clock outputs and artifact.
- Confirm markout is based on the first following snapshot, not an arbitrary delta or a fabricated quote.

PAPER/research-only. No strategy changes, order simulation, live trading, funds, credentials, paid services, new dependencies or local runtime changes. Draft/unmerged; stacked on Project 2 cycle 166, not `main`.
