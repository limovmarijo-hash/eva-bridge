# Project 2 — 30-day USD-M aggTrades archive validation (cycle 14)

## Objective

Extend the cycle-13 one-day real USD-M aggTrades archive smoke to the exact same 30-day UTC window already independently used by PR #161 for raw-trades/Kline reconciliation:

- Start: 2026-11-27 UTC
- End: 2026-12-26 UTC, inclusive
- Symbols: BTCUSDT and SOLUSDT
- Expected archive set: 30 daily archives per symbol, 60 total

This validates a different data product from PR #161. It does not repeat the raw-trades/Kline reconciliation.

## Validator changes

- The single-archive validator now exposes first and last normalized timestamps in addition to aggregate IDs, row count, SHA-256, and CSV member.
- New streaming window validator checks every daily archive and sidecar, ZIP CRC, exact UM seven-column parser contract, strictly increasing aggregate IDs within and across daily boundaries, and nondecreasing timestamps within and across daily boundaries.
- Missing archives, bad checksums, malformed rows, empty archives, duplicate/backwards IDs, and backwards timestamps fail the whole window. Partial windows are not accepted.
- Synthetic tests cover valid cross-day aggregation, repeated IDs, backwards timestamps, missing archives, invalid day counts, and duplicate symbols.

## CI scope

The cycle-14 real-data job downloads the 60 public Binance Vision UM aggTrades ZIPs and their SHA-256 sidecars, verifies each sidecar, then parses every row in all archives. It is isolated from the existing 30-day raw-trades/Kline job, which remains skipped here because PR #161 already verifies that data window.

No order placement, trading, portfolio changes, private API keys, paid services, new dependencies, or changes to main. Draft only until the exact-head 30-day job and all synthetic/Windows CI jobs pass.

## Schema source

The market-specific archive contract is grounded in the official [Binance Public Data README](https://github.com/binance/binance-public-data#data-information): Spot aggTrades include the best-price-match field; USD-M Futures aggTrades do not. This cycle validates the seven-column USD-M archive shape, not the separate REST JSON response.
