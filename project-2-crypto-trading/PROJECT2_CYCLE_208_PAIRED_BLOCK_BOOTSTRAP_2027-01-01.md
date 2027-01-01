# Project 2 — cycle 208: paired block-bootstrap draws across horizons

## Finding

The cycle-207 evaluator described its 10-minute block bootstrap as paired across the 1s, 5s, and 30s horizons, but sampled block IDs separately inside each horizon loop. That preserved deterministic marginal intervals but discarded the intended cross-horizon pairing.

## Change

Draw one sequence of 10-minute blocks per bootstrap replicate and reuse that exact sequence for all three horizons. Each horizon retains its own return sums and confidence interval; the resampling units, replicate count, seed, thresholds, sample gates, and primary decision rule remain unchanged.

## Synthetic regression

Use synthetic rows where 5s and 30s returns are exact scalar multiples of 1s returns for every high/low observation. Under shared paired draws, the bootstrap confidence intervals must preserve those same scale relationships. This test fails to establish the pairing contract if horizons are independently resampled.

## Scope and safety

Historical/PAPER-only. Synthetic data only. No holdout data downloaded or inspected, no pre-registration changed, no strategy or trading logic changed, no live trading, credentials, paid data, new dependencies, or local runtime changes.

## Verification

Require exact-head compilation and the full queue-imbalance test suite on Python 3.10–3.14 and Windows. Keep this PR Draft and unmerged; do not merge to main.
