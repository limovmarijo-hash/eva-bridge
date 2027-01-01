# Project 2 — cycle 243: fail closed on missing Bybit trade match IDs in markout flow

## Finding
The cycle-242 executable-side markout parser required the `trdMatchID` CSV column but did not validate the value on each requested-symbol trade row. An empty or whitespace-only identifier could therefore contribute signed flow even though the archive identity audit treats this field as required for downstream event identification.

## Correction
- Validate each requested-symbol row's `trdMatchID` before using its timestamp, side, size, or price.
- Reject missing, empty, and whitespace-only identifiers with a stable validation error.
- Keep foreign-symbol rows excluded before validating their identifier.
- Add synthetic regressions for empty, whitespace, and tab-only identifiers.

## Verification
Dedicated exact-head CI compiles Project 2 and runs the complete discovered Bybit regression suite on Windows and Python 3.10–3.14. It then re-runs the eight already-allowlisted BTCUSDT/SOLUSDT training archive slices for 2026-12-26 through 2026-12-29. Each JSON report must be inspected independently. No 2026-12-30 holdout or 2026-12-31 data-quality-only archive is accessed.

## Scope and safety
Historical/PAPER-only. No account endpoints, credentials, live orders, funded activity, paid data, new dependencies, strategy tuning, local runtime changes, or changes to trading behavior. Draft/unmerged; stacked directly on Project 2 cycle 242 (#774). No merge to main.
