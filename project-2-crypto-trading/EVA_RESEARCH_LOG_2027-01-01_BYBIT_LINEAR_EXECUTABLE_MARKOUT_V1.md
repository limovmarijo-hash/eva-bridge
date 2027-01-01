# Project 2 — Bybit Linear executable-side markout diagnostic v1

## Why this step
Five same-venue Bybit Linear BTCUSDT/SOLUSDT daily trade + ob200 archives (2026-12-26 through 2026-12-29 and 2026-12-31) now pass independent archive, schema, sequence, replay, clock-alignment and UTC-day checks. The next research gate is to measure a conservative top-of-book directional markout without pretending trade-price movement is an executable fill.

## Strict temporal split
- Markout dates are allowlisted to 2026-12-26, 2026-12-27, 2026-12-28 and 2026-12-29 only.
- 2026-12-30 remains the candidate final holdout and is not downloaded or opened by this tool.
- 2026-12-31 remains data-quality-only; it is later than the candidate holdout and is deliberately excluded from training markout calculations.
- The allowlist rejects all other dates, including the holdout and later data-quality-only date.

## Fixed descriptive method
- Exact-Decimal signed quote notional is netted into non-overlapping UTC-minute buckets; positive flow means aggressive buying and negative flow means aggressive selling.
- The Bybit public-trade schema defines `side` as the taker side (`Buy`/`Sell`); the signed-flow mapping follows that definition ([official Bybit documentation](https://bybit-exchange.github.io/docs/v5/market/recent-trade)).
- One decision is made at each minute boundary; entry latency is stress-tested at three predeclared values: 100 ms, 250 ms and 500 ms. No latency is selected after seeing the results.
- The quote is the latest validated Bybit matching-engine `cts` book state at or before the target time. No future quote is selected. Quote age must be at most 250 ms.
- Horizons are 1 s, 5 s and 30 s from entry. Successive decisions are 60 s apart, so the maximum horizon does not overlap the next decision window.
- Longs enter at ask and exit at bid; shorts enter at bid and exit at ask. Observed spread is therefore embedded in the entry/exit prices.
- A fixed 100 USDT top-of-book depth gate requires both bid and ask displayed notional to support the size at entry, making signal/random/always-long controls use identical eligible samples. Exit-side depth sufficiency is reported separately and never used to filter future outcomes.
- The conservative 24 bp round-trip fee-plus-assumed-slippage hurdle is deducted from gross quote markout. It is not a full fill model.
- A deterministic SHA-256 random-direction control and an always-long control are evaluated on the same eligible minutes. No signal threshold or parameter optimization is used.

## Integrity and precision safeguards
- Reuse the existing Bybit strict identity-bound snapshot/delta replay guard.
- Recheck global TS/CTS monotonicity across all ZIP members and quote-array alignment; the existing per-member audit alone does not establish cross-member ordering.
- Require gzip CRC, ZIP CRC, schema, symbol, timestamp, CTS, update-ID, sequence, snapshot/delta replay, book synchronization, trade/book clock alignment and full UTC-day book coverage before computing markouts.
- Book top-of-book prices/sizes originate from the existing float-based replay guard. Decimal calculations use their shortest round-trip string representations; this remains a diagnostic, not exact-decimal accounting.
- Raw archives remain temporary; only JSON audit/markout reports are uploaded.

## Interpretation limits
This is not a strategy simulator, fill simulator, PnL calculation, significance test or profitability claim. Top-of-book displayed size is not a fill guarantee; queue priority, cancellations after the quote, market impact and actual execution are not modelled. The four-day sample is small and serial dependence remains even with non-overlapping minute decisions. A positive diagnostic would only justify a further falsification gate.

## Safety
Historical/PAPER-only. No API credentials, private account data, live orders, funded activity, paid data, new dependencies or changes to stable EVA runtime. No holdout access and no merge to main.


## Exact-head verification
The dedicated workflow runs the new unit tests across Windows and Python 3.10–3.14, then executes all eight allowlisted date/symbol archive slices. The cycle remains unverified until every test and all eight data reports are inspected on the final head.


The exact-head CI also compiles the full Project 2 directory and runs every discovered `test_*bybit*.py` regression on Windows and Python 3.10–3.14 before the eight archive slices.
