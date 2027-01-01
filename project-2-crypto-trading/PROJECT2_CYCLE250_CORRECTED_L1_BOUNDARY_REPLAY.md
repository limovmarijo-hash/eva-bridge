# Project 2 — cycle 250: replay L1 diagnostic after UTC-boundary correction

## Why this cycle exists

Cycle 248's first hosted diagnostic report (run 53147090467, BTCUSDT, 2026-12-26) was produced before the cycle-249 UTC-minute correction. Its decision loop evaluated 00:01 through the following 00:00 boundary, not the intended half-open UTC-day interval. The report is retained as historical evidence of the pre-correction run only; it is not used as a decision-grade result.

Cycle 249 corrects the schedule to [day_start, day_end), includes 00:00 UTC, excludes the next day's 00:00, and adds boundary regressions. This cycle reruns the same predeclared L1 notional-imbalance diagnostic against the corrected implementation.

## Exact replay scope

- Venue/instruments: public Bybit Linear BTCUSDT and SOLUSDT ob200 archives only.
- Training dates: 2026-12-26 through 2026-12-29 UTC, eight date/symbol combinations.
- Reuse the predeclared signal, quote-age and depth gates, latency scenarios, horizons, controls and 24 bp hurdle from cycle 248 without tuning.
- Run the full Project 2 regression suite on Python 3.10–3.14 and Windows.
- Upload each JSON diagnostic report separately; raw archive bytes remain temporary and are not uploaded or committed.

## Verification and decision gate

Do not treat this cycle as verified until all six unit-test jobs and all eight archive-diagnostic jobs pass on this exact branch head, with one report artifact for every date/symbol pair. Independently inspect report metadata, archive hashes, replay/coverage flags, sample counts and signal-versus-control results.

This is a corrected training-only falsification replay, not realized PnL or a complete execution model. Displayed size is not a fill guarantee; queue position, market impact and passive fills are not simulated. No strategy promotion unless the predeclared controls and net 24 bp hurdle are cleared across the predeclared cells. Any incomplete, inconsistent or negative evidence remains no-go.

The 2026-12-30 candidate holdout and 2026-12-31 data-quality-only day remain untouched. No live trading, account endpoints, credentials, paid data, new dependencies, strategy tuning or local runtime changes. Draft/unmerged; stacked directly on Project 2 cycle 249 (PR #797). No merge to main.
