# Project 2 — cycle 205: pre-register top-of-book queue-imbalance hypothesis

## Research question

Does reconstructed Bybit BTCUSDT top-of-book queue imbalance contain short-horizon directional information about the subsequent mid-price move, independently of the trade-print markout question tested in cycles 201–204?

This is a materially different hypothesis from trade-price-to-future-liquidation-side markouts: the predictor is the displayed best-bid/best-ask size imbalance, the outcome is the future mid-price change, and the sample is drawn from the order-book event stream on a fixed clock grid rather than from individual trades.

## Hypothesis and primary endpoint

At a valid sampling instant, define

`QI = (best_bid_size - best_ask_size) / (best_bid_size + best_ask_size)`.

The directional hypothesis is that stronger positive QI precedes positive mid-price returns, while stronger negative QI precedes negative returns.

The single primary endpoint is the difference in mean 1-second forward mid-price return (basis points) between:
- high-imbalance observations: QI >= +0.5;
- low-imbalance observations: QI <= -0.5.

A sample is one UTC-aligned instant every 10 seconds. At each instant, use only the latest fully reconstructed order-book state whose matching-engine CTS is at or before the instant. Require a positive, non-crossed best bid/ask, positive displayed size on both sides, and the latest applied book event to be no more than 100 ms old. The entry mid-price is the arithmetic mean of best bid and best ask.

The exit mid-price is taken from the first subsequently applied valid book event whose matching-engine CTS is at or after the 1,000 ms deadline. No future event may be used for the entry state. Return is `(exit_mid / entry_mid - 1) * 10,000` bps.

## Fixed evaluation design

- Instrument and venue: Bybit linear BTCUSDT public order-book archive.
- Untouched evaluation window: 2026-12-24 through 2026-12-26 UTC, inclusive.
- Sampling cadence: one sample at each Unix-epoch-aligned 10-second boundary.
- Primary contrast: mean 1-second forward mid-price return for QI >= +0.5 minus the mean for QI <= -0.5.
- Minimum sample gate: at least 10,000 valid samples overall and at least 1,000 observations in each extreme QI group, with all three daily archive-integrity gates passing.
- Uncertainty: 10,000 paired block-bootstrap replicates, resampling UTC 10-minute blocks with replacement; fixed random seed 20270101; report the percentile 95% confidence interval for the high-minus-low contrast.
- Primary signal criterion: the observed high-minus-low contrast must be at least +0.5 bps and the lower bound of its two-sided 95% block-bootstrap interval must be above zero.
- Secondary horizons: 5 seconds and 30 seconds, reported descriptively only; they cannot replace or rescue a failed primary endpoint.
- No post-hoc changes to the QI thresholds, sampling cadence, age limit, horizon, sample gates, bootstrap method, or decision threshold.

## Data-integrity and failure rules

Reconstruct the L2 book strictly in event order. Require valid full snapshots and deltas, correct symbol, monotonic timestamp/CTS/update identifiers, no update-ID gaps, no deletion misses, positive and non-crossed top of book at sampling, and successful archive CRC verification. Preserve the exact daily sample counts and exclusion reasons.

If any daily archive is unavailable, corrupt, incomplete, or fails an integrity gate, report the failure and stop. Do not silently substitute dates, symbols, venues, or data sources. Do not publish a hypothesis result if the minimum sample gate is not met.

## Interpretation and economic boundary

This is a predictive-information diagnostic, not a fill model, queue-position model, executable strategy, or PnL estimate. Even a statistically positive result does not establish an economic edge. Retain the previously fixed illustrative 24 bps round-trip cost scenario (10 bps taker fee plus 2 bps slippage per side); do not lower or recalibrate it to fit the result.

Project 2 remains historical/PAPER-only. No live orders, accounts, credentials, paid data, new dependencies, or local runtime changes are permitted.

## Sequencing

This document is the pre-registration and must remain unchanged after the holdout is inspected. The next implementation cycle may add an isolated order-book-only evaluator and synthetic tests. Only after the evaluator and tests are reviewed should the fixed 2026-12-24–26 holdout be downloaded and evaluated. Record code/test evidence and raw report SHA-256 separately from the result interpretation.

If the primary criterion fails, record the hypothesis as unsupported and do not tune thresholds or repeat the same test on a replacement window.
