# Project 2 — cycle 260: replay the pinned Linear training archives

## Purpose
Cycle 259 introduced and tested an exact-Decimal Bybit standard snapshot/delta book state primitive. This cycle applies it to the eight SHA-pinned BTCUSDT/SOLUSDT Linear training archives from 2026-12-26 through 2026-12-29.

## Replay contract
Each archive is downloaded to temporary storage and rechecked against the exact byte size and SHA-256 established in cycle 255. Its single JSONL member is streamed record by record into a fresh depth-200 Decimal book. A snapshot replaces state; deltas update/insert levels and zero-size levels delete. Standard-channel update-ID jumps are not treated as missing messages. The audit fails closed on malformed JSON, identity/schema errors, invalid deltas, sequence/time regressions, or crossed/empty reconstructed books.

## Output boundary
Only structural metadata is printed: event counts, snapshot/delta counts, terminal-snapshot identity matches, applied-event counts, level counts, and final update/sequence identifiers. No price/size values or market-data files are retained or uploaded. This is data/replay integrity, not a markout, backtest, strategy result, or PnL claim.

The 2026-12-30 candidate holdout remains locked. The 2026-12-31 archive remains data-quality-only and is not accessed. No live trading, credentials, paid data, new dependencies or local runtime changes. Historical/PAPER only.

## Verification
Synthetic tests cover replay accounting and fail-closed behavior. Dedicated exact-head CI compiles Project 2 and runs the full regression suite on Windows/Ubuntu and Python 3.10–3.14, then downloads and replays all eight pinned training archives on one Ubuntu Python 3.12 runner. Do not mark verified until all eleven jobs pass on the final head.
