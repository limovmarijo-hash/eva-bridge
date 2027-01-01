# Project 2 — cycle 166: preserve all Decimal timestamp digits

Cycle 165 correctly retained sub-millisecond timestamps, but independent source inspection found a narrower precision defect: Decimal multiplication uses the active context precision, and Decimal.normalize() can also round. A synthetic value of 1.00000000000000000000000000001 seconds was silently converted to 1000.000000000000000000000000 milliseconds instead of the exact 1000.00000000000000000000000001 ms.

This cycle removes context-sensitive arithmetic from timestamp scaling. It shifts the finite Decimal tuple exponent by three, which converts seconds to milliseconds without rounding any coefficient digits, and serializes the result with fixed-point formatting without normalize().

A regression proves that the full timestamp survives both the ts and cts interval paths. The existing 1.0001-second sub-millisecond regression remains. The workflow is explicitly retargeted to this branch so both real public archive dates are re-scanned on the corrected exact head.

## Verification required
- Python 3.10–3.14 unit tests and compilation.
- Windows unit tests.
- Both public BTCUSDT archive scans for 2026-12-15 and 2026-12-17.
- Inspect exact-head results and artifact; do not infer causes for book-event gaps.

PAPER/research-only. No strategy, replay matching, fees, slippage, live trading, credentials, paid services, new dependencies or local runtime changes. Draft/unmerged; stacked on Project 2 cycle 165, not main.
