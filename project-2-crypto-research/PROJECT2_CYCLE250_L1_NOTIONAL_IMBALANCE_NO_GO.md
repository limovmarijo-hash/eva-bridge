# Project 2 — cycle 250: close the L1 quote-notional imbalance diagnostic (no promotion)

## Question and scope

Cycle 248 pre-registered an independent Bybit Linear top-of-book quote-notional imbalance diagnostic after the earlier signed-minute-flow no-go. Cycle 249 corrected the UTC sampling interval to [day_start, day_end), including the first 00:00 UTC decision and excluding the next day's 00:00 boundary.

This cycle records the independent review of all eight exact-head cycle-248 JSON artifacts after re-running the diagnostic with the cycle-249 boundary correction. It closes this specific training diagnostic gate. It does not tune a strategy or access the 2026-12-30 candidate holdout or 2026-12-31 data-quality-only day.

## Exact-head verification

Project 2 cycle 249 head:
`ede73853abbf7d092d43996057fa97416fc3ec7e`

GitHub Actions:
- Cycle-249 boundary regression run `53149117158`: 6/6 jobs successful (Windows and Python 3.10–3.14).
- Cycle-248 archive diagnostic re-run on the exact cycle-249 head `53149117140`: 14/14 jobs successful (six compile/regression jobs plus eight BTCUSDT/SOLUSDT × 2026-12-26..29 archive jobs).
- Both new boundary regressions visibly pass: first UTC minute boundary included; next-day midnight excluded.
- All eight JSON artifacts were downloaded and independently parsed. ZIP CRC checks pass; every book replay is synchronized, has zero replay errors and zero sequence, timestamp or matching-engine CTS regressions. All eight order books meet the UTC-day timestamp and CTS coverage checks.

## Findings — no promotion

The fixed quote-only diagnostic uses:
- one decision per UTC minute and the last validated order-book quote at or before the decision (no lookahead);
- 100/250/500 ms entry-latency scenarios and 1/5/30 s horizons;
- at least 100 USDT displayed notional on both top-of-book sides at decision and entry;
- deterministic random-direction and always-long controls on identical eligible samples;
- a fixed 24 bp round-trip fee-plus-assumed-slippage hurdle.

Across the eight archive-days and 72 latency/horizon/report cells:
- Every one of the 72 signal net-after-hurdle mean markouts is negative, ranging from -25.693194 bp to -23.736905 bp.
- The signal gross mean exceeds the deterministic random-direction control in 68/72 cells and the always-long control in 69/72 cells. That relative ranking does not overcome the predeclared 24 bp hurdle.
- Sample-weighted gross means by symbol are approximately +0.1223 bp for BTCUSDT and -1.4372 bp for SOLUSDT. After the fixed hurdle, the corresponding means are approximately -23.8777 bp and -25.4372 bp.
- BTC's small positive gross average is far below the hurdle; SOL's gross average is negative. Neither supports strategy promotion.
- Each archive report has 1,331–1,421 eligible decisions per latency scenario. These are quote-markout observations, not realized fills, realized PnL or a full execution model.

Sample-weighted gross means (basis points), shown as signal / deterministic random-direction / always-long:

| Symbol | Entry latency | 1 s | 5 s | 30 s |
|---|---:|---:|---:|---:|
| BTCUSDT | 100 ms | +0.1380 / +0.0014 / -0.0205 | +0.1919 / -0.0098 / +0.0144 | +0.1388 / +0.0162 / -0.0384 |
| BTCUSDT | 250 ms | +0.1047 / +0.0061 / -0.0213 | +0.1626 / +0.0022 / +0.0114 | +0.1242 / +0.0052 / -0.0369 |
| BTCUSDT | 500 ms | +0.0760 / +0.0174 / -0.0184 | +0.1126 / -0.0050 / +0.0089 | +0.0519 / +0.0217 / -0.0421 |
| SOLUSDT | 100 ms | -1.4672 / -1.6620 / -1.6651 | -1.3078 / -1.6741 / -1.6447 | -1.3727 / -1.6622 / -1.7129 |
| SOLUSDT | 250 ms | -1.5197 / -1.6540 / -1.6724 | -1.3590 / -1.6691 / -1.6606 | -1.4414 / -1.6675 / -1.6997 |
| SOLUSDT | 500 ms | -1.5551 / -1.6735 / -1.6836 | -1.4110 / -1.6709 / -1.6773 | -1.5027 / -1.6886 / -1.7012 |

## Decision

Close the L1 quote-notional imbalance training diagnostic as no-go for strategy promotion. Do not select assets, latency or horizons after observing these results; do not lower the 24 bp hurdle; do not access the candidate holdout to rescue a failed training result. Any future hypothesis must be independently motivated and pre-registered before new training evaluation.

The reports are order-book-only quote diagnostics. The false trade-coverage field is not interpreted as trade validation: no trade archive or fill simulation is claimed by this experiment. Displayed size is not a fill guarantee; queue position, market impact and passive fills are not simulated.

No live trading, account endpoints, credentials, funded activity, paid data, new dependencies, strategy tuning or local runtime changes. Historical/PAPER only. Draft/unmerged; stacked directly on Project 2 cycle 249 (#797). No merge to main.
