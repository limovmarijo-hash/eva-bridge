# Project 2 — cycle 248: predeclare an independent L1 notional-imbalance diagnostic

## Research question

After cycle 244 rejected promotion of signed-minute trade flow, test one independent hypothesis: whether the displayed quote-notional imbalance at the best bid and ask contains short-horizon directional information.

The signal is the sign of:

(bid price × bid size − ask price × ask size) / (bid price × bid size + ask price × ask size)

Positive values indicate a long signal; negative values indicate a short signal. Exact zero is excluded.

## Predeclared protocol

- Venue/instrument: Bybit Linear BTCUSDT and SOLUSDT only.
- Training dates: 2026-12-26 through 2026-12-29 UTC only.
- One decision at each UTC-minute boundary, independent of trade-flow sign or activity.
- Use the last validated book quote at or before the decision boundary; never look ahead.
- Maximum decision/entry/exit quote age: 250 ms.
- Require both displayed top-of-book sides to show at least 100 USDT at decision and entry.
- Entry latency scenarios: 100, 250 and 500 ms.
- Exit horizons: 1, 5 and 30 seconds; decision interval is 60 seconds, so windows do not overlap.
- Compare on identical eligible samples with deterministic random-direction and always-long controls.
- Preserve the existing 24 bp round-trip fee-plus-assumed-slippage hurdle.
- Report every symbol/day/latency/horizon cell independently; do not tune thresholds or select assets after observing results.

## Data and validation

Use only the existing public Bybit Linear ob200 daily order-book archives. Require ZIP CRC, schema, symbol identity, monotonic TS/CTS/update IDs/sequences, complete snapshot/delta replay, synchronized book state, aligned quote arrays, and the established UTC-day TS/CTS coverage checks. Raw archives remain temporary; upload only JSON diagnostic reports.

## Falsification and decision gate

This is a training-only diagnostic, not realized PnL or a full execution model. Displayed size is not a fill guarantee; queue position, market impact and passive fills are not simulated. A positive gross mean is insufficient. Do not promote the signal unless it shows a repeatable advantage over both controls and clears the fixed 24 bp net hurdle across the predeclared cells. Any negative or inconsistent result remains a no-go.

The 2026-12-30 candidate holdout and 2026-12-31 data-quality-only day remain untouched. No live trading, account endpoints, credentials, paid data, new dependencies, strategy tuning, or local runtime changes. PAPER/historical only.
