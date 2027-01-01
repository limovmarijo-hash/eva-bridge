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


## Supplemental aggregation-sensitivity diagnostics — 2027-01-01

A separate exploratory pass checked whether the broad result changes under alternative trade-price aggregation conventions. It used the same four dates (2026-12-26 through 2026-12-29) and left 2026-12-30 untouched. Unlike the primary screen above, this supplemental pass used floating-point aggregates; it is descriptive only and is not a replacement for the exact-decimal primary result.

### Event-level quote-notional-weighted trade-price markout

Each aggTrade was retained independently. For a trade at time (t), the future reference is the first subsequent trade with timestamp at or after (t+h). The weighted statistic is `sum(signed_quote_notional × log(future_trade_price / current_trade_price)) / sum(abs(signed_quote_notional)) × 10,000`. The same-direction share is an unweighted fraction of trades whose signed direction agrees with the subsequent trade-price change.

| Symbol | Horizon | Weighted markout (bp) | Unweighted same-direction share | Valid trades |
|---|---:|---:|---:|---:|
| BTCUSDT | 1s | +0.653 | 64.4% | 6,012,587 |
| BTCUSDT | 5s | +0.579 | 59.8% | 6,012,427 |
| BTCUSDT | 30s | +0.323 | 53.7% | 6,011,433 |
| BTCUSDT | 60s | +0.313 | 52.3% | 6,010,262 |
| SOLUSDT | 1s | +0.477 | 10.9% | 683,331 |
| SOLUSDT | 5s | +0.582 | 22.0% | 683,295 |
| SOLUSDT | 30s | +0.450 | 37.0% | 683,090 |
| SOLUSDT | 60s | +0.347 | 40.4% | 682,904 |

The quote-notional-weighted event-level means were positive on each of the four dates for both symbols at all horizons. That does not imply broad directional accuracy: SOLUSDT's unweighted same-direction share is very low at short horizons, so a small number of larger prints can dominate the notional-weighted mean.

### Second-netted quote-flow sensitivity

A separate calculation first netted signed quote notional within each Unix-aligned second, then weighted the subsequent trade-price log return by the absolute net flow. The current reference is the last trade price in that second; the future reference is the first active second at or after the horizon.

| Symbol | Horizon | Weighted markout (bp) | Same-direction active-second share | Valid seconds |
|---|---:|---:|---:|---:|
| BTCUSDT | 1s | -0.151 | 31.1% | 332,570 |
| BTCUSDT | 5s | -0.170 | 44.0% | 332,555 |
| BTCUSDT | 30s | -0.491 | 49.7% | 332,459 |
| BTCUSDT | 60s | -0.502 | 49.7% | 332,351 |
| SOLUSDT | 1s | +0.021 | 15.0% | 274,944 |
| SOLUSDT | 5s | +0.150 | 24.6% | 274,930 |
| SOLUSDT | 30s | -0.002 | 38.3% | 274,849 |
| SOLUSDT | 60s | -0.124 | 41.4% | 274,759 |

The event-level and second-netted estimates differ materially, including sign changes. This is aggregation sensitivity, not a basis for selecting the more favorable statistic. Within-second netting suppresses offsetting flow; event-level notional weighting can be dominated by a few large prints. Neither is an executable-side markout.

### Minute imbalance versus forward trade-price return

For each minute, signed quote-notional imbalance (`signed / total`) was correlated with the forward log return from the last trade price in that minute to the last trade price in the first active minute at or after the stated horizon.

| Symbol | Forward horizon | Pearson correlation | Observations |
|---|---:|---:|---:|
| BTCUSDT | 1 min | -0.0036 | 5,756 |
| BTCUSDT | 5 min | -0.0130 | 5,740 |
| BTCUSDT | 30 min | -0.0436 | 5,640 |
| SOLUSDT | 1 min | -0.0033 | 5,756 |
| SOLUSDT | 5 min | -0.0051 | 5,740 |
| SOLUSDT | 30 min | -0.0097 | 5,640 |

These pooled linear correlations are small. The sample is only four consecutive dates; observations overlap and are serially dependent. No significance test, time-aligned random-direction control, strategy threshold, transaction-cost simulation, or PnL calculation was performed. All results remain trade-price-only and cannot establish predictive edge or profitability.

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
