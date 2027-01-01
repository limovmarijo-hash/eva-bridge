# Project 2 — cycle 207: fail closed on incomplete paired block bootstrap

## Finding

The cycle-206 evaluator correctly counts completed bootstrap draws, but it previously calculated percentile bounds from only the subset of draws that happened to contain both extreme QI groups. With high and low observations concentrated in different 10-minute blocks, this silently conditions the bootstrap distribution and can produce an apparently valid interval from fewer than the 10,000 pre-registered replicates.

## Change

Keep the frozen thresholds, sample gates, seed, block resampling, horizons, and primary signal criterion unchanged. Require every requested replicate to complete for every horizon. If any horizon has fewer completed draws, return `BOOTSTRAP_INCOMPLETE`, retain completion counts for diagnosis, and explicitly withhold a supported primary signal.

## Synthetic regression

Create sparse/segregated blocks where the overall and group sample gates pass but many resamples omit one extreme group. Verify the evaluator fails closed and does not publish a signal. Existing deterministic complete-bootstrap and insufficient-sample tests remain in place.

## Scope

Historical/PAPER-only. No holdout data is downloaded or inspected. No market-data adapter, strategy, live trading, credentials, paid data, dependencies, or local runtime changes. The cycle-205 pre-registration remains unchanged.

## Verification

Require exact-head compilation and tests on Python 3.10–3.14 and Windows. Draft/unmerged; stacked on cycle 206 (#682), not main.
