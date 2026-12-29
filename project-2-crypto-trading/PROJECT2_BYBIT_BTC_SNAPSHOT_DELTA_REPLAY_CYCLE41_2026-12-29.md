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


## Exact-head results — 2026-12-29

- Verified code head: `7945fdbc3682807393311fce9666fb435984dbc2`.
- Workflow run `52606954369`: all seven jobs passed — Python 3.10–3.14, Windows, and full hosted-runner book replay.
- Overall status: `BOOK_REPLAY_OK`.
- Artifact `18180837223`, SHA-256 `eddaf1dd08988c584ae1f957d52a90d81fe55d98a5d9ce06b68e66f1232c2bbf`.
- Re-downloaded orderbook archive: 192,769,342 bytes; SHA-256 `e1c6b9949e019babb86a6a5e1403566a4b79950d35bf88fb9e52f0657bd42204`; ZIP CRC passed.

### Full-day replay

- 863,238 messages: 2 snapshots and 863,236 deltas.
- Both snapshots had exactly 200 bids and 200 asks.
- The reconstructed book immediately before the next snapshot contained exactly 200 bid and 200 ask levels.
- The next full snapshot matched the reconstructed book exactly on both sides: zero missing levels, zero extra levels and zero size mismatches.
- Update IDs: first snapshot `4032748`, final snapshot `4895984`; 0 update-ID gaps and 0 regressions.
- 0 sequence regressions, 0 `ts` regressions, 0 `cts` regressions.
- 8,611,842 zero-size deletions applied; 0 deletion misses.
- ZIP member was read to EOF; CRC passed.
- Raw archive was temporary and removed after the run; `retained_archive_bytes=0`.

This validates the visible BTCUSDT Level-200 snapshot/delta reconstruction for this single day against Bybit's own next full snapshot. It does not establish fill quality, queue priority, hidden liquidity, latency or profitability.

## Next gate

Use the verified replay state and the primary `cts` clock to compare each trade's price and aggressor side with the immediately preceding reconstructed opposite-side book. Keep trade-price presence, best-price equality, and out-of-book cases as separate descriptive metrics. Do not infer fills or strategy edge from simple price presence.
