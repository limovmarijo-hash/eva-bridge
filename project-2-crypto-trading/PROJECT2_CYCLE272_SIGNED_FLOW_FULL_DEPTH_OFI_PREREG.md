# Project 2 — cycle 272: preregister causal signed-flow and full-depth OFI falsification

## Decision context

Cycle 269/270 closed the fixed five-level microprice/depth-pressure diagnostic as no-go for strategy promotion: 0/36 cells cleared the unchanged 24 bp hurdle. Cycle 271 independently verified the eight Bybit Linear public trade archives for the same four training dates as the pinned order-book archives. This cycle preregisters a distinct, bounded hypothesis before any new feature outcome is calculated.

This is a **method contract only**. It does not calculate signals, inspect the candidate holdout, select thresholds, estimate profitability, simulate fills, or promote a strategy.

## Fixed source and temporal scope

- Venue/market: Bybit Linear only.
- Instruments: BTCUSDT and SOLUSDT.
- Training dates: 2026-12-26 through 2026-12-29 UTC, inclusive.
- Inputs: the eight cycle-255 SHA-pinned 200-level order-book archives and the eight cycle-271 verified public trade archives for the matching symbol/date pairs.
- The exact trade-archive byte sizes and SHA-256 values must match the independently reviewed cycle-271 aggregate artifact. The exact order-book byte sizes and SHA-256 values must match the existing cycle-255 manifest.
- The 2026-12-30 candidate holdout remains locked and must not be downloaded or opened.
- 2026-12-31 remains data-quality-only and must not be used in feature or markout calculations.
- Raw archives remain temporary. Only aggregate JSON metadata and statistics may be uploaded.

## Causal bucket contract

Use non-overlapping UTC-minute decision intervals. For a decision boundary (t), form features only from the completed half-open interval ([t-60s,t)). Trade timestamps are parsed as exact Decimal seconds and converted to integer milliseconds only for UTC-minute assignment. Book messages are replayed in original archive order through the identity-bound exact-Decimal 200-level standard-book replay; matching-engine CTS determines the UTC-minute bucket.

The historical trade CSV has no public V5 cross-sequence field. Therefore:

- Do not merge trade and book events into a claimed deterministic event-by-event sequence.
- Do not infer a same-millisecond ordering between a trade and a book delta.
- Aggregate each source independently into the same completed UTC-minute interval.
- Report equal-time and within-bucket ambiguity as data limitations.
- Never use any event with timestamp at or after (t) to construct the feature for decision (t).

## Two separate preregistered features

1. **Signed aggressive quote notional.** For every validated non-RPI trade (`RPI=0`) in the completed minute, calculate (s_i p_i q_i), where (s_i=+1) for taker side Buy and (s_i=-1) for taker side Sell. Sum using Decimal arithmetic. Direction is the sign of the sum; exact zero is neutral and excluded. Do not select a flow threshold. Exclude `RPI=1` rows from this feature and report their count separately: Bybit documents that RPI orders are excluded from the standard API order book, so mixing those prints with standard displayed-book OFI would break the source-alignment assumption. The fixed cycle-271 training sample has zero RPI rows across all eight archives; preserve that as an observed sample fact, not a future assumption.

2. **Full-depth displayed-notional OFI.** For each valid book delta in the completed minute, calculate bid-side and ask-side displayed notional across the current top 200 levels before and after applying the delta. The event contribution is (Delta B_{200}-Delta A_{200}). Sum contributions in original book-stream order and normalize by the combined bid-plus-ask displayed notional at the start of the minute. Direction is the sign of the normalized sum; exact zero is neutral and excluded. A snapshot reset inside the interval, incomplete 200-level baseline, replay error, invalid state, or unavailable starting denominator invalidates that minute's OFI observation; never treat a snapshot replacement as ordinary order flow.

The two features are evaluated separately. No feature combination, post-result threshold, asset selection, latency selection, horizon selection, or cost adjustment is allowed.

## Fixed markout protocol

- One decision at each UTC-minute boundary; maximum markout horizon is 30 seconds, so successive decision windows do not overlap.
- Entry latency scenarios: 100 ms, 250 ms and 500 ms, all reported separately.
- Exit horizons: 1 second, 5 seconds and 30 seconds from entry.
- Use the latest validated Decimal book state with matching-engine CTS at or before each entry/exit target. Maximum quote age is 250 ms; never select a future quote.
- At entry require both best bid and best ask displayed notional to be at least 100 USDT. This is an eligibility gate, not a fill guarantee.
- Longs enter at ask and exit at bid; shorts enter at bid and exit at ask. Observed spread is embedded.
- Compare each feature against deterministic SHA-256 random-direction and always-long controls on that feature's identical eligible minutes. Reuse the already established `deterministic_random_direction(date_utc, symbol, decision_minute_start_ms)` implementation unchanged: hash the ASCII key `eva-p2-random-control-v1|{date_utc}|{symbol}|{decision_minute_start_ms}` with SHA-256 and choose +1 when the least-significant bit of digest byte 0 is 1, otherwise -1. The always-long control is +1 on every identical eligible minute.
- Deduct the unchanged 24 bp round-trip fee-plus-assumed-slippage hurdle. Report gross and net results separately.
- Retain all symbol/date/feature/latency/horizon cells. Report per-day signs and sample counts; do not pool away adverse cells.
- Do not claim significance, realized PnL, execution quality, passive fills, or profitability from this four-day descriptive training sample.

## Integrity and fail-closed requirements

Before any markout calculation, require exact archive identity and byte-size checks, gzip/ZIP CRC, exact CSV schema including RPI, valid binary RPI flags, positive Decimal price/size, valid taker side and trade identity, UTC-day bounds, monotonic source timestamps, exact topic/symbol binding, duplicate-key rejection, Decimal snapshot/delta replay, valid update-ID/sequence progression, non-crossed book state, full-day coverage, and aligned quote arrays.

Report RPI and non-RPI counts separately. Cycle 271 found zero RPI rows in all eight training archives; this is a property of the verified sample, not permission to assume future archives have no RPI records.

If archive identity, replay, coverage, or the predeclared quote-age/depth eligibility fails, report the failure and stop. Do not weaken the gates to obtain more samples.

## Interpretation gate

This cycle tests only whether completed-minute aggressive flow and full-depth displayed-book changes contain a repeatable, causal directional association with later executable-side top-of-book markouts under the fixed cost floor. It is not a strategy simulator. Even a positive training result would only justify a separate review and a later, independently preregistered falsification stage; it would not authorize holdout access or strategy promotion.

## Safety and project boundaries

Historical/PAPER only. No live orders, account endpoints, credentials, funded activity, paid data, new dependencies, strategy tuning, holdout access, or local runtime changes. The existing stable Project 2 behavior and Project 4 runtime are untouched. No merge to main.

Draft/unmerged; stacked directly on Project 2 cycle 271 (#849). This preregistration must be reviewed before implementation or calculation of any cycle-272 feature outcome.
