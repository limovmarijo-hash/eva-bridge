# Project 2 — cycle 251: preregister microprice and depth-imbalance diagnostics

## Why this is a separate hypothesis

Cycle 250 closed the L1 quote-notional imbalance diagnostic as no-go: all 72 signal means were negative after the fixed 24 bp hurdle. That result is preserved and will not be re-labelled, tuned or used to select assets, latency or horizons.

The next independently motivated feature family is book-state pressure rather than quote-notional imbalance:
1. **Microprice displacement:** the top-of-book size-weighted price relative to mid.
2. **Five-level depth imbalance:** the difference between summed bid and ask base-asset sizes over the first five validated levels, divided by their sum.

These are two separately evaluated, predeclared hypotheses. They are not combined or tuned against each other. This document fixes the definitions and decision rules before any new feature markout is calculated.

## Fixed signal definitions

For the best bid price/size (b, q_b) and best ask price/size (a, q_a):

- Mid: (m=(a+b)/2).
- Microprice: (mu=(a q_b+b q_a)/(q_b+q_a)).
- Microprice signal: long when ((mu-m)/m 	imes 10{,}000 > 0); short when it is below zero; exact zero is excluded.
- Five-level depth imbalance: (D=(sum_{i=1}^{5}q_{b,i}-sum_{i=1}^{5}q_{a,i})/(sum_{i=1}^{5}q_{b,i}+sum_{i=1}^{5}q_{a,i})).
- Depth signal: long when (D>0); short when (D<0); exact zero is excluded.

Use the first five levels from a validated, synchronized Bybit Linear order-book state. A snapshot with fewer than five valid levels on either side is ineligible. Use Decimal values from the validated replay representation; do not introduce float-based feature arithmetic.

## Predeclared data and sampling protocol

- Venue/instruments: Bybit Linear BTCUSDT and SOLUSDT only.
- Training dates: 2026-12-26 through 2026-12-29 UTC only.
- The 2026-12-30 candidate holdout remains locked. The 2026-12-31 archive remains data-quality-only and is excluded from all signal calculations.
- One decision at each UTC-minute boundary in the half-open interval [day_start, day_end).
- At each decision, use only the last validated book state with matching-engine CTS at or before the decision time. Maximum quote age is 250 ms. Never use a future snapshot.
- Entry latencies: 100, 250 and 500 ms, all reported separately.
- Exit horizons: 1, 5 and 30 seconds from the entry target. No parameter or horizon is selected after observing results.
- At decision and entry, require at least 100 USDT displayed notional on both top-of-book sides. This is an eligibility gate, not a fill guarantee.
- Long markout enters at ask and exits at bid. Short markout enters at bid and exits at ask. Observed spread is embedded in the gross markout.
- Each signal is compared with deterministic random-direction and always-long controls on that signal's identical eligible minutes. Report all dates, symbols, latency and horizon cells; do not pool away adverse cells.
- Deduct the unchanged 24 bp round-trip fee-plus-assumed-slippage hurdle. Report gross and net results, eligible/rejected counts, quote ages, spread, depth and missing-feature counts.
- No signal threshold, feature combination, symbol selection, latency selection, horizon selection or cost adjustment is permitted after seeing outcomes.

## Integrity and falsification gates

Before calculating markouts, require the existing archive audit and identity-bound book replay to pass: archive CRC, schema, symbol identity, monotonic timestamps/CTS/update IDs/sequences, snapshot/delta integrity, synchronized book state, UTC-day coverage and aligned feature arrays. Fail closed on invalid, crossed/locked, stale or incomplete book states.

The two feature hypotheses remain separate. A positive gross mean is insufficient. A feature is no-go if its net-after-hurdle results fail the predeclared gate or do not show a repeatable advantage over both controls. No candidate holdout access is authorized by this cycle. Even a training pass only permits a later, separately preregistered walk-forward/falsification stage; it is not strategy promotion, realized PnL or profitability evidence.

## Scope and safety

Historical/PAPER-only. No live orders, real funds, trading credentials, private account endpoints, paid data, new dependencies or local runtime changes. No strategy tuning and no holdout access. This cycle is a preregistration record only; it does not calculate new market results. Draft/unmerged, stacked directly on Project 2 cycle 250 (#803). No merge to main.
