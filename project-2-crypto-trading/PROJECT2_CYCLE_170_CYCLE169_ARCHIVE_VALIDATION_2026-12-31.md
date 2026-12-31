# Project 2 — cycle 170: exact-head archive validation of post-final-trade snapshots

This is a documentation-only audit of the already completed cycle-169 exact-head archive run. It uses the retained artifact from workflow run `52964344715` (artifact `18329668044`), whose ZIP SHA-256 is `5ba64f2a7213ee98b88f899d44f7fa30c638fde11bc4bc7bfa2ed47c21c13bea`. The two JSON files were inspected directly; no archive was downloaded again.

## Verification of the cycle-169 invariant

For both historical windows and independently for `ts` and `cts`, the selected first following snapshot is strictly later than the exact Decimal timestamp of the final in-gap trade:

| Date | Clock | In-gap trades | Final trade timestamp (ms) | Snapshot timestamp (ms) | Delay (ms) | Immediate raw markout |
|---|---:|---:|---:|---:|---:|---:|
| 2026-12-15 | ts | 738 | 1797321270468.7 | 1797321270488 | 19.3 | -0.0113224637681 bps |
| 2026-12-15 | cts | 738 | 1797321270468.7 | 1797321270485 | 16.3 | -0.0113224637681 bps |
| 2026-12-17 | ts | 43 | 1797497789029.9 | 1797497789284 | 254.1 | +0.0110846557328 bps |
| 2026-12-17 | cts | 43 | 1797497789029.9 | 1797497789280 | 250.1 | +0.0110846557328 bps |

All four comparisons satisfy `snapshot_timestamp_ms > last_trade_timestamp_ms`. Both windows report a measured first-snapshot midpoint and preserve the independent clock outputs.

## Interpretation and limits

- The first window contains 738 trades (233 Buy / 505 Sell); the second contains 43 (34 Buy / 9 Sell). The observed signed size imbalances are approximately -0.5453 and +0.4491 respectively.
- The observed snapshot delays differ materially: about 16–19 ms in the first window versus 250–254 ms in the second. These are first-available-snapshot observations, not fixed-horizon returns.
- The immediate markouts are extremely small and have opposite signs. They are not evidence of a predictive edge, a strategy, or profitable execution.
- These are two previously selected historical outlier windows, not a representative sample. No generalization, strategy adjustment, matching change, fee/slippage change, or live trading is justified by this audit.

## Exact-head workflow evidence

The cycle-169 workflow run completed successfully. Its Python 3.10–3.14 matrix and Windows scanner tests passed; the dedicated archive job successfully scanned both dates and uploaded the two-file artifact. The separate bounded scanner workflow and trade-gap workflow also completed successfully on the same head.

PAPER/research-only. Documentation-only; no scanner, strategy, matching, fees, slippage, credentials, paid services, new dependencies, archive downloads or local runtime changes.

Draft/unmerged; stacked directly on Project 2 cycle 169, not `main`. No merge to `main`.
