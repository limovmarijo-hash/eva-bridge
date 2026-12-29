# Project 2 — cycle 41: Bybit BTCUSDT snapshot/delta book reconstruction

Date: 2026-12-29  
Base: Cycle 40 verified monotonic Bybit `ts` and `cts` clocks, exact 200×200 snapshot depth, and preceding-message timing diagnostics.

## Objective

Reconstruct the full visible L2 book from the initial snapshot and every delta, then compare the reconstructed top 200 bid/ask levels with the next full snapshot in the same daily archive.

## Replay rules

- First snapshot initializes bid and ask maps.
- Every delta sets the new size at each listed price.
- A zero size removes that price level.
- A subsequent snapshot is compared with the current reconstructed top 200 levels before it replaces local state.
- Price and size are compared using exact decimal values, not binary floating point.
- The replay records update-ID gaps, sequence/timestamp regressions, deletion misses, and every snapshot comparison; it does not silently repair them.
- ZIP member is read to EOF so CRC validation executes. Raw archive is temporary and not retained.

## Verification gate

Require:
- Python 3.10–3.14 and Windows unit tests;
- exactly one expected order-book archive member;
- at least two snapshots and one subsequent snapshot comparison;
- 200 bid and 200 ask levels in each snapshot;
- zero parse/missing-field/symbol/timestamp/cts/update-ID/sequence regressions;
- every snapshot comparison, including the final one, to match exactly.

Update-ID gaps and deletion misses are reported separately for interpretation; they are not silently discarded.

## Limits

A successful final-snapshot comparison validates this day's visible L2 reconstruction against Bybit's own next snapshot. It does not prove trade/book synchronization, executable fills, queue priority, hidden liquidity, latency, or profitability. The next step after this gate is price/side matching of trades against the reconstructed preceding book, not live execution.

Historical/PAPER-only. No API credentials, accounts, live orders, paid data, new dependencies, secrets, or local Lenovo changes. Draft only; no merge to `main`.
