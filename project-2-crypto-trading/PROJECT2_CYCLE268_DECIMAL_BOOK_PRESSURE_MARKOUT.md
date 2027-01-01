# Project 2 — cycle 268: evaluate preregistered Decimal book-pressure features

## Purpose

Cycle 251 preregistered two independent Bybit Linear book-state hypotheses: top-of-book microprice displacement and five-level depth imbalance. Cycle 252 implemented their Decimal feature contract; cycle 260 replayed all eight pinned BTCUSDT/SOLUSDT training book archives through the Decimal standard snapshot/delta book. This cycle joins those completed pieces and evaluates the already-fixed training diagnostic without changing its definitions.

## Fixed protocol

- Instruments: Bybit Linear BTCUSDT and SOLUSDT.
- Training dates only: 2026-12-26 through 2026-12-29 UTC, using the exact byte-size and SHA-256-pinned cycle-255 archives.
- Each archive is streamed from temporary storage and replayed through the identity-bound 200-level Decimal book. ZIP CRC is checked by reading the sole JSONL member to EOF.
- One decision at each UTC-minute boundary in the half-open interval [day_start, day_end).
- Use the last fully replayed book state with matching-engine CTS at or before each target. Maximum quote age is 250 ms; no lookahead.
- Evaluate microprice displacement and five-level depth imbalance separately. Exact zero is excluded; no feature combination or threshold tuning.
- Entry latencies: 100, 250 and 500 ms. Exit horizons: 1, 5 and 30 seconds. All cells are retained.
- At decision and entry, require at least 100 USDT displayed notional on both top-of-book sides. Exit quote age is checked, but future exit depth is not used to filter samples.
- Long markout enters at ask and exits at bid; short enters at bid and exits at ask. Observed spread is embedded.
- Compare each feature with the established deterministic SHA-256 random-direction control and always-long control on identical eligible samples.
- Deduct the unchanged 24 bp round-trip fee-plus-assumed-slippage hurdle.

## Integrity and output

The report includes only archive identity/size, replay and sampling counts, and aggregate Decimal markout statistics. Raw archives, price levels, sizes, account data and credentials are not retained or uploaded. Feature arithmetic and markout calculations remain Decimal; conversion to floating point is not used for calculations.

The report is a training-only falsification diagnostic, not realized PnL, an execution/fill simulation, a profitability claim or strategy promotion. Adverse cells are retained and reported separately; no asset, latency or horizon is selected after observing results.

## Exclusions and verification

The 2026-12-30 candidate holdout remains locked. The 2026-12-31 archive remains data-quality-only and is not accessed. No live trading, account endpoints, credentials, paid data, new dependencies, strategy tuning or local runtime changes. Historical/PAPER only.

Synthetic tests run on Windows and Ubuntu with Python 3.10–3.14. A single Ubuntu Python 3.12 job downloads and replays the eight pinned training archives and uploads only the aggregate JSON report. Do not mark the diagnostic complete until all exact-head jobs pass and the eight archive reports are independently checked.

Draft/unmerged; stacked directly on Project 2 cycle 267 (#837). No merge to main.
