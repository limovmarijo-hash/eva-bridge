# Project 2 — cycle 204: independent holdout results and research gate

## Scope and provenance

This evidence-only checkpoint records the pre-registered independent Bybit BTCUSDT linear public trade/L2 holdout from cycle 203. It does not change strategy logic, parameters, execution assumptions, or trading mode.

- Holdout: 2026-12-21 through 2026-12-23 UTC.
- Exact source PR/head: #673, `5e05d9b7cecd0b494ff21a0c67d3eefbcc31a8a4`.
- Pull-request audit run: `53051877498` — all seven jobs succeeded, including the three-day audit.
- Push audit run: `53051872496` — all seven jobs succeeded.
- PR audit artifact: `bybit-btc-causal-markout-cycle203-holdout`, artifact ID `18366926223`.
- Downloaded report SHA-256: `740b14829eb7ad71f4b390f95ce05a8fed43b70e2da8d5090e7343d821f6ea48`.
- Audit timestamp: `2026-12-31T23:21:33.917160+00:00`.
- Overall status: `MULTI_DAY_TRADE_BOOK_MATCH_AUDIT_OK`.

The report confirms all daily checks and cross-day CTS/TS/trade-timestamp chronology passed. Across the three days it contains 10,670,098 trade rows, 2,591,605 order-book messages (2,591,599 deltas and six snapshots), zero invalid trade rows, zero invalid snapshot-gap counter values, and zero snapshot update-ID gap events.

## Pooled causal markout results

The event-time rule remains the first subsequently applied book event whose matching-engine CTS is at or after the horizon deadline. Buy aggressors are marked against the future visible best bid; Sell aggressors against the future visible best ask. Pooling uses summed markouts divided by resolved trade counts.

| Horizon | Side | Resolved / considered | Coverage | Mean gross (bps) | Mean net at 24 bps (bps) |
|---|---|---:|---:|---:|---:|
| 1 s | Buy | 5,310,578 / 5,310,578 | 100.0000% | 0.7423 | -23.2577 |
| 1 s | Sell | 5,358,812 / 5,358,812 | 100.0000% | 0.6326 | -23.3674 |
| 5 s | Buy | 5,310,249 / 5,310,578 | 99.9938% | 0.8265 | -23.1735 |
| 5 s | Sell | 5,358,774 / 5,358,812 | 99.9993% | 0.5936 | -23.4064 |
| 30 s | Buy | 5,309,690 / 5,310,578 | 99.9833% | 0.8990 | -23.1010 |
| 30 s | Sell | 5,357,890 / 5,358,812 | 99.9828% | 0.4577 | -23.5423 |

The fixed illustrative cost scenario is 24 bps round trip (10 bps taker fee plus 2 bps slippage per side). Every pooled gross mean is below 1 bp and far below that assumed cost. Unresolved end-of-window observations are retained in the considered counts and reported rather than silently discarded.

## Descriptive comparison with the prior window

The earlier 2026-12-18 through 2026-12-20 audit artifact from cycle 201 was also retrieved from run `53049442974`. Its report SHA-256 is `b5e890bb71bcd1f9f151d3c20e3c65cfe30d6d8c412d94dc85f4fcaa420bf878`; its daily integrity and cross-day chronology gates passed.

| Horizon | Buy gross: prior → holdout | Sell gross: prior → holdout |
|---|---:|---:|
| 1 s | 0.6075 → 0.7423 bps | 0.7110 → 0.6326 bps |
| 5 s | 0.6906 → 0.8265 bps | 0.7934 → 0.5936 bps |
| 30 s | 0.9104 → 0.8990 bps | 0.6436 → 0.4577 bps |

This is a descriptive comparison of two short historical windows, not a significance test, strategy backtest, execution simulation, or evidence of a stable predictive edge. Both windows show sub-1-bp gross means across sides and horizons.

## Research decision

**No positive economic edge is established under the pre-registered 24 bps round-trip cost scenario.** Do not tune parameters or lower the cost assumption to fit these results. Keep Project 2 historical/PAPER-only; no live orders, accounts, credentials, paid data, new dependencies, or local runtime changes.

Any future research should first justify a materially different, independently pre-registered hypothesis and evaluation design. Re-running or extending the same markout calculation without a specific falsifiable question is not useful progress.

## Verification and safety

- Exact cycle-203 PR-head unit matrix and Windows tests: 6/6 succeeded.
- Exact cycle-203 PR-head holdout audit: 7/7 succeeded.
- Exact cycle-203 push holdout audit: 7/7 succeeded.
- This checkpoint is documentation-only, stacked on cycle 203 (#673), and remains Draft/unmerged. Do not merge to `main`.
