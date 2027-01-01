# Project 2 — explicit raw/aggregate ID-range coverage gate (cycle 21)

## Finding carried forward

Cycle 18 verified 29 BTCUSDT raw-trade rows outside USD-M aggTrade ID ranges across four daily archives. Cycle 19 documented the market-specific archive/API schema gaps. Cycle 20 established that the documented public recent-trades endpoint cannot retrieve those historical IDs with their RPI marker and that the exact-ID historical endpoint requires an already-authorized API key.

The 29 rows remain unclassified. This cycle does not attempt to infer their trade type.

## Isolated diagnostic improvement

Add `raw_trade_id_range_coverage_complete` to each crosswalk report:

- `true` only when every raw trade ID in that daily raw archive lies inside a reported aggTrade ID range.
- `false` when one or more raw rows lie outside the aggTrade ID ranges.
- The field describes ID-range coverage only. It does not claim that uncovered rows are missing, corrupt, RPI, insurance-fund, ADL, or otherwise classified.
- Keep `status=DIAGNOSTIC_COMPLETE` and the existing `review_required` semantics unchanged; this is a separate explicit coverage dimension.

Synthetic tests prove both true and false outcomes. The focused real-data CI job rechecks the four known BTC dates and asserts the gate is false for all 29 uncovered rows after official SHA-256 sidecars pass.

## Interpretation and boundaries

Do not treat a report with `raw_trade_id_range_coverage_complete=false` as a complete raw-to-aggregate ID-range crosswalk for downstream analysis. Do not silently drop the uncovered rows or infer their type. This field is not a trading signal and does not establish execution completeness, Kline equivalence, or profitability.

Historical/PAPER-only. Public archive reads and ephemeral GitHub Actions only. No API credentials, API requests, live orders, funds, paid services, new dependencies, `main`, or stable runtime changes. Draft only; no merge.
