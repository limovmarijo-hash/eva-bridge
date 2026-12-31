# Project 2 — cycle 171: reject non-standard JSON constants in archive events

## Finding

Source review found that the bounded order-book archive scanner used Python's default `json.loads()` behavior. That decoder accepts the non-standard constants `NaN`, `Infinity`, and `-Infinity`, even though none is a valid JSON value. The scanner validates the fields it consumes, but an invalid constant in an otherwise unused extension field could pass unnoticed.

## Change

Add a small strict constant hook to the archive event decoder. All three non-standard tokens now fail closed with `nonstandard_json_constant`. Add synthetic archive regressions for each token, while preserving existing event parsing and timestamp/clock behavior.

## Validation

The exact-head workflow runs the complete bounded scanner suite on Python 3.10–3.14 and Windows, then repeats the two established public archive scans (2026-12-15 and 2026-12-17) on this exact head. Archive scans remain bounded and read-only; outputs are temporary workflow artifacts.

## Scope and limits

PAPER/research-only. No strategy, replay matching, fees, slippage, order simulation, live trading, credentials, paid services, new dependencies or local runtime changes. The two historical windows remain selected outliers, not a representative sample or evidence of predictive edge.

Draft/unmerged; stacked directly on Project 2 cycle 170, not `main`. No merge to `main`.
