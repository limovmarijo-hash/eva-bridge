# Project 2 — cycle 87: preserve complete bounded snapshot mismatch evidence

## Finding

The seven-day PAPER audit (2026-12-14 through 2026-12-20) still reports `REVIEW_REQUIRED` because the 2026-12-17 intermediate BTCUSDT snapshot at cts `1797497789280` / update ID `1763700` differs from the reconstructed book. Cycle 86 records the immediately preceding applied delta, but only five sample price levels per mismatch category are retained.

## Isolated diagnostic improvement

- Preserve every missing, extra, and size-mismatched price level in each snapshot comparison.
- Keep the existing counts, five-item samples, comparison result, and all pass/fail rules unchanged.
- Bound the additional evidence by the configured comparison depth (200 levels per side).
- Add a deterministic regression proving complete bid/ask evidence and the depth bound.
- Re-run the seven-day PAPER audit and retain the new report as a short-lived CI artifact.

## Verification boundary

This is diagnostic-only. It does not repair or waive the 2026-12-17 mismatch, infer fills, change trading strategy, or alter the historical data source. `REVIEW_REQUIRED` remains mandatory for every non-reset snapshot mismatch, even when the final snapshot later matches.

No live trading, credentials, accounts, orders, funds, secrets, paid services, new dependencies, or local Lenovo/EVA runtime changes. Draft/unmerged; stacked on Project 2 cycle 86, not `main`.
