# Project 2 — cycle 206: isolated queue-imbalance statistical evaluator

## Purpose

Implement the statistical layer declared by cycle 205 without inspecting the fixed holdout. This layer consumes already validated sample rows and does not download, reconstruct, or retain market data.

## Frozen contract

- QI: (best bid size - best ask size) / (best bid size + best ask size).
- High group: QI >= +0.5. Low group: QI <= -0.5.
- Primary outcome: 1-second forward mid-price return; 5s and 30s are descriptive only.
- Primary contrast: high-group mean minus low-group mean.
- Confidence interval: 10,000 paired UTC 10-minute block-bootstrap replicates, seed 20270101, percentile 95% interval.
- Signal criterion: primary contrast >= +0.5 bps and lower confidence bound > 0.
- Sample gates: >=10,000 valid rows overall and >=1,000 in each extreme group.

## Implemented boundary

The new pure module validates finite positive top-level sizes, computes QI and signed mid-price returns, validates sample rows, enforces fixed groups and sample gates, and produces deterministic block-bootstrap summaries for all three horizons. It does not claim that raw archive replay or holdout evaluation is complete.

## Synthetic verification

Tests cover:
- QI sign, balance, and nonpositive/nonfinite size rejection;
- signed return arithmetic;
- insufficient-sample fail-closed behavior;
- deterministic paired block bootstrap and all horizon outputs;
- rejection of booleans and nonfinite sample values.

## Next integration step

A separate cycle must connect the statistical layer to a causal streaming L2 replay adapter. That adapter must enforce CTS ordering, 10-second UTC sampling, 100 ms entry freshness, and the first valid event at/after each forward horizon. Only after independent synthetic replay tests and archive integrity checks pass may the fixed 2026-12-24–26 holdout be evaluated.

Historical/PAPER-only. No live orders, credentials, paid data, new dependencies, or local runtime changes. Draft/unmerged; no merge to main.
