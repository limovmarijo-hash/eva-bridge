# Project 2 — BTC22 Decimal precision audit, 2026-12-28

Base: `research/project2-windows-junction-regressions-2026-12-28`  
Base commit: `d3c052304527902401527cfc7e3c8ebde261d424`  
Working branch: `research/project2-btc22-exact-decimal-aggregation-2026-12-28`

## Finding

An independent source audit found that the BTC22 raw-trades reconciler used the process-default Decimal precision (28) for:
- total base and quote volume;
- taker-buy base and quote volume;
- subtraction of the four raw totals from the Kline totals.

A sufficiently large but syntactically valid synthetic input could therefore round an aggregate or its difference before exact comparison. That could turn a correct match into a false discrepancy, or conceal a small difference after rounding. This is a correctness gap in the generic reconciler; it is not evidence that the actual BTC22 dataset is affected.

## Isolated correction

- Added local-context exact Decimal addition and subtraction helpers.
- Precision is derived from each pair's adjusted exponent and minimum exponent, so it covers the complete significant range of the operands without changing the process-wide Decimal context.
- Applied the helpers to all four raw-trade aggregates and all four Kline-minus-raw comparisons.
- Added an end-to-end synthetic regression with two 30-digit integer amounts plus cents. It proves exact zero differences for all four totals and detects a one-cent Kline mismatch. Integer-cent arithmetic independently confirms the expected aggregate:
  `1999999999999999999999999999999.98`.

## Boundaries

- Synthetic data only; no real BTC22 archives were accessed or changed.
- No strategy, PAPER result, trading API, order, funds, or financial transaction changed.
- Existing report-path protections and Windows junction coverage are preserved.
- Isolated Draft branch stacked on PR #54; no merge to `main`.

## Verification status

- Exact post-write source and test files were fetched again from the working branch.
- The current Draft is stacked on PR #54 and contains the reconciler, its tests, the audit note, and the branch-specific CI trigger. The exact code/test head above passed CI; the final documentation-only updates do not alter the tested code or tests.
- Exact code/test head: `c34840f548061d9824b48ced1737984f09cf8c9e`. GitHub Actions run `52350589913` completed successfully: all 6 jobs passed; Python 3.10–3.14 each compiled the reconciler and passed all 17 synthetic tests, and the Windows path-guard job passed all 17 tests.
- The real BTCUSDT 2026-12-22 raw-trades/Kline reconciliation remains a separate local-staging evidence gate.

## Next gate

Review the complete CI matrix on the exact head, then retain the real-archive run as pending until the local staging host and matching checksum-verified Kline archive are available. Project 2 remains PAPER-only.
