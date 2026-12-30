# Project 2 — cycle 70: reject invalid replay events before BTC state mutation

## Independent finding

The separate snapshot/delta replay path had three gaps not covered by the daily archive audit and trade/book matcher:
- Foreign or missing-symbol events incremented a counter but continued into the BTC replay book and time/sequence state.
- A delta before the initial snapshot was counted as a parse error only after its timestamps, update ID, and sequence had already changed replay state.
- `int()` accepted booleans, floats (truncating them), and numeric strings for JSON time and sequence fields.

These paths could contaminate snapshot comparisons and replay diagnostics even when the final status became review-required.

## Isolated correction

Keep generic message counts and mismatch visibility. Skip foreign and unidentified symbols before parsing or state updates. Require actual JSON integers for `ts`, `cts`, `u`, and `seq`; parse both book sides before mutation. Reject a delta without an initialized snapshot before updating timestamps, sequence values, update IDs, or replay state.

## Regression

Add cases for foreign and missing symbols, a premature delta, and boolean/float/string numeric fields interleaved with valid BTCUSDT snapshot/delta/snapshot messages. Verify no contaminated timestamps, regressions, sequence state, delta counts, or snapshot comparisons.

## Scope and safeguards

Historical/PAPER-only order-book reconstruction. No strategy changes, live trading, credentials, paid data, secrets, new dependencies, or local Lenovo changes. Invalid input remains counted and the replay remains fail-closed.

Draft/unmerged; stacked on Project 2 cycle 68, not main.
