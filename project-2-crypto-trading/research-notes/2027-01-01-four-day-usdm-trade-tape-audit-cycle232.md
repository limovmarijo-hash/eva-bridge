# Project 2 — supplemental aggregation sensitivity and Bybit L2 source audit (cycle 232)

**Status:** supplemental exploratory research note; not a strategy result, backtest, executable markout, or profitability claim. The primary exact-decimal four-day screen and archive provenance are already recorded in the cycle-231 research log and manifest (PR #743); this note adds alternative aggregation diagnostics and a new historical order-book source audit.

## Scope and data boundary

This audit follows cycle 231 and uses only the four dates **2026-12-26 through 2026-12-29 UTC** from the verified Binance USD-M Futures BTCUSDT/SOLUSDT aggTrades artifact.

- Source workflow run: `53096305255` (archive-acquisition and Windows offline-test jobs both successful).
- Artifact: `project2-verified-usdm-multi-day-aggtrades`, ID `18384321688`.
- The **2026-12-30** BTCUSDT/SOLUSDT slice is deliberately excluded from this analysis and remains locked as a future holdout.
- No raw archive is added to the repository. This note contains derived summary statistics and source hashes only.

| UTC date | BTCUSDT rows | SOLUSDT rows |
|---|---:|---:|
| 2026-12-26 | 1,218,245 | 141,934 |
| 2026-12-27 | 1,414,641 | 156,337 |
| 2026-12-28 | 1,781,155 | 189,915 |
| 2026-12-29 | 1,598,574 | 195,154 |
| **Total** | **6,012,615** | **683,340** |

Each nested archive's SHA-256 was independently recomputed and matched its official sidecar; ZIP CRC checks passed. The four-day row totals above match the validated archive manifests.

### Source archive SHA-256

| UTC date | BTCUSDT | SOLUSDT |
|---|---|---|
| 2026-12-26 | `15ad900ffb6b22607ac35e236968b95f3340c5ae0b019cfa958f90fc522605c7` | `680add4c11642b1bb714227e4597e499baab4b0af1275f70a9747c018ca8dc73` |
| 2026-12-27 | `9b0f8f964cf6f96e8428e7ca8e700f40a3a41a0357eba319d0e34f330de88efd` | `c34feb7f37a47ccda739b83caa9fcddb400a4cd24e3b8485969f130fae543f0e` |
| 2026-12-28 | `276777330975bcd2712b5d9a90c99ad61ce4fad31e1e5868f5c60606deb76a54` | `8cd009d2119fa456994e1d75ab6b25cfaaa29df19bb36bb837c0b884481fb573` |
| 2026-12-29 | `aa78ce1948c83d22f83fa763c469d24ffc458d0d4095feed046a611bd50b29d1` | `f87ec5fc20b7639bcef3e9450e7462e2d436da1eaa243557f0f5b7f176970512` |

## Relation to the primary cycle-231 screen

The exact-decimal cycle-231 screen in PR #743 is the primary one-second directional-bucket reference. Its reference-price convention and unweighted bucket-mean statistic differ from the notional-weighted event-level and second-netted calculations below. The numerical results are therefore not directly comparable. This supplement is intentionally a sensitivity check, not a replacement or correction of the primary screen.

## Method

The Binance `is_buyer_maker` flag determines the aggressor side for this proxy:
- `false`: buyer was taker; signed quote notional is positive.
- `true`: buyer was maker, so seller was taker; signed quote notional is negative.

For each UTC second, trades were aggregated into:
- signed quote notional: `sum(sign × price × quantity)`;
- total quote notional: `sum(price × quantity)`;
- last observed trade price in that second.

For horizon (h), the trade-price-only markout proxy is:

`10,000 × sum(flow_s × ln(P_{first active second ≥ s+h} / P_last,s)) / sum(abs(flow_s))`

where `flow_s` is the net signed quote notional in second `s`. A negative value means the subsequent trade-price movement was, on this coarse aggregation, against the net aggressor flow. It is not a fill-price or executable-side markout.

A separate minute-level diagnostic uses signed quote-notional imbalance (`signed / total`) during minute `m` and its Pearson correlation with the forward log return from the last trade price in minute `m` to the last trade price in the first active minute at or after `m+h`. All horizons begin after the minute feature is fully observed.

Calculations used floating-point aggregates for exploratory summaries only. No Decimal PnL, transaction-cost model, threshold selection, strategy optimization, or trade simulation was performed.

## Results — second-bucket signed trade-price markout

Values are basis points; positive-bucket share is the fraction of active-second observations for which net signed flow and subsequent log price change had the same sign.

| Symbol | Horizon | Weighted markout (bps) | Positive-bucket share | Valid seconds |
|---|---:|---:|---:|---:|
| BTCUSDT | 1 s | -0.151 | 31.1% | 332,570 |
| BTCUSDT | 5 s | -0.170 | 44.0% | 332,555 |
| BTCUSDT | 30 s | -0.491 | 49.7% | 332,459 |
| BTCUSDT | 60 s | -0.502 | 49.7% | 332,351 |
| SOLUSDT | 1 s | +0.021 | 15.0% | 274,944 |
| SOLUSDT | 5 s | +0.150 | 24.6% | 274,930 |
| SOLUSDT | 30 s | -0.002 | 38.3% | 274,849 |
| SOLUSDT | 60 s | -0.124 | 41.4% | 274,759 |

Daily sign consistency is incomplete. BTCUSDT's 1-second and 5-second pooled markouts were negative on three of four days; SOLUSDT's 1-second results changed sign and its 30-second result changed sign on 2026-12-29. These observations are descriptive only and do not establish persistence.

## Results — minute imbalance versus forward trade-price return

| Symbol | Forward horizon | Pearson correlation | Observations |
|---|---:|---:|---:|
| BTCUSDT | 1 min | -0.0036 | 5,756 |
| BTCUSDT | 5 min | -0.0130 | 5,740 |
| BTCUSDT | 30 min | -0.0436 | 5,640 |
| SOLUSDT | 1 min | -0.0033 | 5,756 |
| SOLUSDT | 5 min | -0.0051 | 5,740 |
| SOLUSDT | 30 min | -0.0097 | 5,640 |

The pooled linear correlations are small. Daily correlations are not uniformly stable, and the sample covers only four consecutive dates. No statistical-significance, out-of-sample, or predictive-edge claim is made.

## Event-level cross-check

A second calculation retained each aggTrade independently instead of netting opposite aggressors within a second. For each trade at time (t), it selects the first subsequent trade with timestamp at or after (t+h), then weights the signed log price change by that trade's absolute quote notional. This is still a trade-price-only proxy, not a mid-price or executable fill markout.

| Symbol | Horizon | Event-level weighted markout (bps) | Unweighted same-direction trade share | Valid trades |
|---|---:|---:|---:|---:|
| BTCUSDT | 1 s | +0.653 | 64.4% | 6,012,587 |
| BTCUSDT | 5 s | +0.579 | 59.8% | 6,012,427 |
| BTCUSDT | 30 s | +0.323 | 53.7% | 6,011,433 |
| BTCUSDT | 60 s | +0.313 | 52.3% | 6,010,262 |
| SOLUSDT | 1 s | +0.477 | 10.9% | 683,331 |
| SOLUSDT | 5 s | +0.582 | 22.0% | 683,295 |
| SOLUSDT | 30 s | +0.450 | 37.0% | 683,090 |
| SOLUSDT | 60 s | +0.347 | 40.4% | 682,904 |

The event-level weighted markout was positive on each of the four dates for both symbols at all four horizons. However, the unweighted same-direction share for SOLUSDT is very low at short horizons, showing that a small subset of larger quote-notional observations can dominate a notional-weighted mean. This is not broad trade-level directional accuracy.

The event-level and second-netted calculations differ materially, including sign changes. This is an important aggregation sensitivity, not a reason to select the more favorable result: second-level netting suppresses offsetting flow, while event-level weighting can be dominated by a few large prints. Both are retained as separate descriptive diagnostics and neither establishes a trading edge.

## Interpretation and limitations

1. This is a causal, timestamp-ordered **trade-tape proxy** only. The current bucket's feature is known at its end; the future price reference is selected from a later active bucket.
2. Within-second netting can hide opposing aggressive flows. The metric does not preserve event-level queue position or quote state.
3. AggTrades do not provide historical bid/ask quotes, synchronized L2 depth, queue priority, passive-fill probability, or executable liquidation prices.
4. The reported markouts omit spread, fees, latency, market impact, slippage, funding, and all execution constraints. They must not be interpreted as realized or hypothetical strategy PnL.
5. The four-day exploratory sample is not a pre-registered holdout. The 2026-12-30 slice remains untouched by this analysis.
6. No parameter tuning or strategy change follows from these statistics. L2-dependent hypotheses remain blocked until an appropriate synchronized, sequence-valid historical order-book dataset is available.

## Historical order-book source audit — important venue distinction

The earlier Project 2 source audit checked the **Bybit Spot** directories, which ended on 2026-12-19. That result must not be generalized to Bybit Linear Futures.

A fresh check of the public Bybit linear order-book directory listings found matching `ob200` filenames for BTCUSDT and SOLUSDT on 2026-12-26, 2026-12-27, 2026-12-28, 2026-12-29 and 2026-12-30:
- [BTCUSDT linear order-book directory](https://quote-saver.bycsi.com/orderbook/linear/BTCUSDT/)
- [SOLUSDT linear order-book directory](https://quote-saver.bycsi.com/orderbook/linear/SOLUSDT/)
- [Bybit historical-data page](https://www.bybit.com/derivatives/en/history-data)

Independent technical documentation describes the linear archive format as daily ZIP files containing JSONL snapshots and incremental deltas, with up to 200 levels per side after 2025-08-21 and approximately 100 ms update cadence ([archive format and example](https://www.bybit.com/en/derivative-activity/history-data); [technical format reference](https://github-wiki-see.page/m/sbOogway/sbt2/wiki/Source-Bybit and https://github.com/MaxGnesi/systematic-trading-notes/blob/master/lectures/extended/24-the-order-book/lecture.md)). This is a promising no-cost route to actual L2 evidence, unlike Binance's discontinued historical L2/bookTicker export.

**Verification boundary:** this check established directory-listing presence only. The ZIP bytes were not downloaded in this execution environment; archive CRC, snapshot/delta continuity, update-ID sequence, timestamp monotonicity, full-day coverage, and matching Bybit trade coverage are still unverified. Do not treat the listing as validated market data. The older Bybit Spot listing result and this Linear Futures result refer to different market categories.

Do not mix Binance trades with Bybit order-book events as if they were one synchronized venue feed. The next sample must pair Bybit Linear BTCUSDT/SOLUSDT trades with the corresponding Bybit Linear book data for the same dates, then pass the existing strict replay guard. Keep 2026-12-30 reserved as the untouched holdout; do not download or inspect its contents for outcome analysis.

## Next research gate

Keep 2026-12-30 locked. Before any strategy inference, define the feature and evaluation protocol in advance, obtain synchronized sequence-valid quote/order-book evidence for executable-side analysis, and separately test whether the observed trade-tape proxies survive a genuinely untouched future holdout. Until then, these results are data-quality and hypothesis-screening evidence only.

## Scope and safety

Public historical market data only. No account endpoints, API keys, credentials, live orders, funded activity, paid services, new dependencies, runtime changes, or raw archive commits. This note is stacked on the cycle-231 provenance work and does not modify `main`.
