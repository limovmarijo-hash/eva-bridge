# Project 2 research screen — 2027-01-01
## Signed aggressive quote-flow, trade-price-only markouts

**Classification:** exploratory descriptive screen; not a strategy backtest and not evidence of profitability.

## Data and holdout discipline

Source: checksum-verified Binance USD-M Futures daily aggTrades, BTCUSDT and SOLUSDT, 2026-12-26 through 2026-12-29 UTC. The acquisition provenance and all ten archive hashes are recorded in `research-data-manifests/binance-usdm-aggtrades-2026-12-26_to_2026-12-30.json`.

The 2026-12-30 slice was excluded from all feature/markout calculations and remains reserved as an untouched candidate holdout. It was inspected only for archive integrity and manifest reconciliation, not for outcome analysis.

Raw USD-M CSV `transact_time` is milliseconds; it was converted to integer microseconds before event-time bucketing. The aggressor mapping is:
- `is_buyer_maker=false`: aggressive buyer, positive signed quote notional;
- `is_buyer_maker=true`: aggressive seller, negative signed quote notional.

## Fixed descriptive method

1. Group each day's trades into Unix-aligned one-second buckets.
2. For each bucket, sum signed quote notional `sign × price × quantity`; do not optimize a flow threshold.
3. Use the last trade price strictly before the bucket end as the reference price.
4. For horizons 1s, 5s and 30s, use the first trade with timestamp greater than or equal to bucket-end plus the horizon as the future reference.
5. Calculate directional trade-price markout in basis points:
   `sign(signed_flow) × (future_trade_price / reference_trade_price − 1) × 10,000`.
6. Exclude only zero-net-flow buckets and buckets without a future trade inside the same daily file.

The calculations use exact decimal price/quantity values. The reported samples contain overlapping forward horizons and are serially dependent.

## Results — 2026-12-26 to 2026-12-29 only

| Symbol | Horizon | Samples | Mean directional markout (bp) | Median (bp) | Positive | Zero | Negative |
|---|---:|---:|---:|---:|---:|---:|---:|
| BTCUSDT | 1s | 332,566 | +0.0417 | 0.0000 | 31.22% | 34.85% | 33.93% |
| BTCUSDT | 5s | 332,551 | +0.0794 | 0.0000 | 43.89% | 13.81% | 42.30% |
| BTCUSDT | 30s | 332,455 | +0.0665 | 0.0000 | 49.70% | 1.22% | 49.08% |
| SOLUSDT | 1s | 274,941 | −0.2833 | 0.0000 | 15.86% | 52.03% | 32.11% |
| SOLUSDT | 5s | 274,927 | −0.2471 | 0.0000 | 25.09% | 38.30% | 36.61% |
| SOLUSDT | 30s | 274,847 | −0.2553 | 0.0000 | 38.37% | 17.02% | 44.62% |

## Interpretation and limitations

- The unfiltered one-second signed-flow direction produced very small average trade-price markouts for BTC (about 0.04–0.08 bp) and negative averages for SOL (about −0.25 to −0.28 bp) in this four-day exploratory slice.
- These raw averages are far below the existing 24 bp round-trip fee-plus-assumed-slippage research floor. That floor itself is not a complete spread-inclusive execution model.
- The median markout is zero at all reported horizons, reflecting discrete trade-price observations. Positive averages do not imply a majority of positive outcomes.
- This is not an executable-side markout: aggTrades contain no historical bid/ask quote, spread, depth, queue position or passive-fill evidence.
- No random-entry/time-aligned control, significance test, parameter threshold, stop/exit rule, walk-forward selection or PnL simulation was performed. The overlapping observations must not be treated as independent samples.
- The results do not reject all possible selective order-flow strategies. They do show that the broad, unfiltered sign of one-second aggressive quote flow is not, by itself, promising enough to justify a profitability claim.

## Historical order-book source audit

The free historical-data path has an important limitation:
- A Binance Public Data collaborator states that historical L2 archives and their download script are no longer provided; USD-M `bookTicker` history ends on 2024-03-30 ([official repository issue #371](https://github.com/binance/binance-public-data/issues/371), collaborator comment 2026-10-06).
- Binance's `bookDepth` export is a much coarser 30-second series of cumulative depth/notional bands by percentage distance from mid, not a sequence-valid full L2 book ([issue #447](https://github.com/binance/binance-public-data/issues/447), collaborator explanation 2026-05-12; [issue #437](https://github.com/binance/binance-public-data/issues/437)).
- An open data-quality report documents inner ask bands (+0.2%, +1%, +2%) freezing from 2026-09-03 across USD-M symbols despite matching published checksums ([issue #496](https://github.com/binance/binance-public-data/issues/496)).
- Another report documents checksum-valid but incomplete UTC-day `bookDepth` archives for 2026-10-07 and 2026-10-09 ([issue #512](https://github.com/binance/binance-public-data/issues/512)).

The December 2026 `bookDepth` files have not yet been downloaded or independently validated in this work. Do not assume the September exporter defect was fixed. If `bookDepth` is later used as a coarse liquidity-regime proxy, first verify all 2,880 expected 30-second snapshots per UTC day, exact percentage-band coverage, timestamp cadence, and per-band variation in both `depth` and `notional`; quarantine frozen or internally inconsistent bands. It must never be relabelled as full L2 or used to simulate queue position/passive fills.

## Next falsification gate

Keep 2026-12-30 locked. Before examining it, define and implement a reproducible training-only test with time-aligned random-direction controls, non-overlapping decision samples, explicit latency stress and a predeclared selection rule. Do not convert trade-price proxies into executable fills. True L2/OFI/microprice hypotheses remain blocked: Binance says its historical L2 archives are no longer provided, and the available `bookDepth` export is coarse and has a documented frozen-band defect. Only independently validated, non-frozen `bookDepth` bands may be considered later as a 30-second liquidity-regime proxy.

**Status:** PAPER/historical only. No live orders, funded activity, trading credentials, profitability claim or strategy promotion.
