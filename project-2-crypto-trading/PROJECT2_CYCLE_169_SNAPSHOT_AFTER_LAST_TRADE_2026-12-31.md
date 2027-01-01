# Project 2 — cycle 169: choose the first snapshot after the final in-gap trade

A source-level review found a temporal-ordering gap in the cycle-167 first-snapshot markout. The scanner selected the first snapshot with a timestamp later than the target trade timestamp. However, the gap contains a sequence of trades, and the final in-gap trade can occur later than that target. In that case, the selected snapshot could precede the trade used as the markout reference, producing a temporally invalid comparison.

## Correction

For each independent clock (`ts` and `cts`), select the earliest snapshot whose integer book timestamp is strictly greater than the exact Decimal timestamp of that clock's final in-gap trade. The markout remains unavailable when no such snapshot exists. The two clocks continue to use their own trade populations and snapshot streams.

## Regression coverage

- A snapshot after the target but before the final in-gap trade is skipped.
- The first snapshot strictly after a fractional-millisecond final trade is selected.
- A snapshot equal to the final trade timestamp is not considered following.
- Missing final trade yields no selected snapshot.

The selection is isolated in a small pure helper, preserving the existing archive parsing, interval boundaries, flow calculations and markout arithmetic.

## Verification

The exact-head workflow must run the full synthetic scanner suite on Python 3.10–3.14 and Windows, then re-scan the two already studied public archive dates (2026-12-15 and 2026-12-17). Inspect both `ts` and `cts` outputs and confirm that the selected snapshot timestamp is strictly greater than the final in-gap trade timestamp in each clock. The previous cycle-167 artifact is not treated as proof for this corrected implementation.

## Scope and limits

PAPER/research-only. No strategy, replay matching, fees, slippage, order simulation, live trading, credentials, paid services, new dependencies or local runtime changes. The two historical dates remain selected outlier windows, not a representative sample or evidence of a repeatable edge.

Draft/unmerged; stacked directly on Project 2 cycle 168, not `main`. No merge to `main`.
