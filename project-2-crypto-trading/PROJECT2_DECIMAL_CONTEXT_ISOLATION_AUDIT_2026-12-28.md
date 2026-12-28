# Project 2 — Decimal context isolation regression, 2026-12-28

Base: BTC22 exact Decimal aggregation branch at `5f65826c5e099e67bc58f613f927c24e3bd8b7ea`.  
Working branch: `research/project2-decimal-context-isolation-2026-12-28`.

## Independent audit

The BTC22 reconciler now performs exact additions/subtractions inside `decimal.localcontext()`. The existing large-amount regression verifies numerical exactness, but does not directly assert that a caller's process-wide Decimal precision is unchanged.

## Isolated test-only addition

- Run both exact helpers while the active caller context is deliberately reduced to precision 6.
- Verify a 30-digit-plus-cents sum remains exact.
- Verify the subtraction remains exact.
- Verify the caller's Decimal precision remains 6 after both helper calls.

## Boundaries

Synthetic unit test only. No raw Binance archive, checksum sidecar, market data, strategy, PAPER result, real orders, funds, API keys, paid service or subscription is accessed or changed. No production code change and no merge to `main`.

## Verification

The full Project 2 test/compile matrix and Windows path-guard workflow must pass on the exact final head. The real BTCUSDT 2026-12-22 raw-trades/Kline reconciliation remains a separate local-staging evidence gate.
