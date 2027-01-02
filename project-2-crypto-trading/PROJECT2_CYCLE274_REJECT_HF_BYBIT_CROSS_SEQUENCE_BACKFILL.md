# Project 2 — cycle 274: reject a free Bybit recording as a cross-sequence backfill

## Purpose

Evaluate one newly identified public candidate against the cycle-272 requirement: a free historical source must preserve compatible cross-sequence identifiers for both Bybit Linear trades and order-book updates over the same dates and instruments. This is a schema/provenance feasibility review only.

## Candidate reviewed

- Dataset: `Goooddy/crypto-lob-stream`, v2.
- Dataset card: https://huggingface.co/datasets/Goooddy/crypto-lob-stream
- Data dictionary: https://huggingface.co/datasets/Goooddy/crypto-lob-stream/blob/main/DATA_DICTIONARY.md
- Recorder: https://github.com/Goodie-Goody/crypto-lob-stream
- Review date: 2027-01-02.

The dataset card describes independently recorded public market-data streams and daily Parquet files. It states a CC BY-NC-SA 4.0 licence for the compilation, free for non-commercial research and education, while explicitly noting that the exchanges retain rights in underlying market data. It also documents missing days and says futures markets have not yet been independently compared with a second recording.

## Schema findings

The published v2 data dictionary does not satisfy the required cross-sequence contract for Bybit Linear:

1. The `trades` table contains receive time, exchange time, trade ID, price, quantity and buyer-maker direction. It does not publish the Bybit trade `seq` cross-sequence field.
2. The Bybit/Bybit Linear `depth` table publishes `first_update_id` and `last_update_id`, both mapped to the order-book update ID `u`. It does not publish the separate order-book `seq` cross-sequence field.
3. The Bybit Linear `trade_id` values that arrive as UUID text are converted to a fixed 64-bit hash from 12 Dec 2026. A trade ID is not a substitute for the missing common cross-sequence field.
4. The dictionary declares `price` and `quantity` as float64, not the original exact decimal wire strings required by the existing Decimal-only Project 2 path.
5. The dataset documents connection/gap records and variable coverage. Exact per-day BTCUSDT/SOLUSDT coverage and integrity for 2026-12-26 through 2026-12-29 have not been independently checked in this review.

## Decision

**Reject this dataset as a deterministic historical trade/book cross-sequence backfill source.** Its presence of both trade and depth rows does not establish a common event sequence. Do not infer cross-sequence values from receive timestamps, exchange timestamps, update IDs, trade IDs, file order or nearest-neighbour matching.

The dataset may be considered separately in a future, explicitly scoped independent-recording or data-quality comparison, but only after its licence, exact date coverage, raw schema, provenance and precision limitations are reviewed. That would not repair the missing sequence in the original Bybit CSV archives and is not authorized by this cycle.

## Research boundary

- Keep the 2026-12-30 candidate holdout locked.
- Keep 2026-12-31 data-quality-only.
- No archive or dataset files were downloaded in this review.
- No sequence was reconstructed; no strategy, signal outcome, markout, fill simulation or profitability claim was produced.
- No new dependency, paid data, account endpoint, credential, live trading or local runtime change.
- No merge to main.

## Next admissible gate

Continue looking only for a free source whose published and sample-verified raw schemas retain the same exchange cross-sequence identifier on both the Bybit Linear trade and book streams, plus exact decimal price/size representation and matching historical coverage. If no such source is found, preserve the current no-go boundary and do not claim deterministic historical synchronization.

Draft/unmerged; documentation-only feasibility decision, stacked on Project 2 cycle 273 (#857).
