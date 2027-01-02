# Project 2 — cycle 291: reject public LOB candidate without retained trade cross-sequence

**Assessment date:** 2027-01-02  
**Scope:** source/schema feasibility only; no data download, no holdout access, no strategy calculation.

## Candidate reviewed

Goooddy/crypto-lob-stream, Hugging Face dataset, DOI 10.57967/hf/12530, published under CC BY-NC-SA 4.0. The dataset advertises free non-commercial access to tick-level trades and order-book changes. Its v2 coverage begins 2026-08-20, but has a documented full recording interruption from 2026-10-31 through 2026-12-06. Bybit Linear depth is 200 levels from the 2026-12-17 recorder restart; earlier Bybit Linear depth was 50 levels.

Sources:
- Dataset card: https://huggingface.co/datasets/Goooddy/crypto-lob-stream
- v2 data dictionary: https://huggingface.co/datasets/Goooddy/crypto-lob-stream/blob/main/DATA_DICTIONARY.md
- Recorder source and feature table: https://github.com/Goodie-Goody/crypto_lob_stream_pypi
- Bybit public trade WebSocket: https://bybit-exchange.github.io/docs/v5/websocket/public/trade
- Bybit public order-book WebSocket: https://bybit-exchange.github.io/docs/v5/websocket/public/orderbook
- Bybit recent public trades REST: https://bybit-exchange.github.io/docs/v5/market/recent-trade

## Schema findings

1. The published v2 `trades` table documents `timestamp_ms`, `exchange_ts`, `exchange`, `asset`, `trade_id`, `price`, `quantity`, `buyer_maker`, and (for applicable OKX rows) `fill_count`. It does **not** publish the Bybit trade `seq` cross-sequence field.
2. The v2 `depth` table publishes `first_update_id` and `last_update_id`. For Bybit and Bybit Linear these are the book update ID `u`, not the common trade/book `seq`.
3. The dataset defines `timestamp_ms` as recorder receive time and `exchange_ts` as exchange event time. Neither is a substitute for the omitted cross-sequence value. Arrival timestamps can tie at millisecond resolution and do not establish matching-engine ordering.
4. The dictionary notes Bybit Linear trade IDs may be UUID text hashed to 64 bits. The stable hash was introduced on 2026-12-12; earlier IDs are not comparable across recorder days.
5. Bybit's official public trade WebSocket does expose `seq` per trade item, and its order-book WebSocket exposes `seq` per book message. The candidate dataset's published normalized trade schema drops the trade-side `seq`. The visible `v2/` table inventory lists checkpoints, connections, coverage, depth, funding, funding settlements, gaps, liquidations, maintenance, manifests, open interest, snapshots, and trades; it contains no published `raw` table or raw event-envelope table.
6. Bybit's recent-trades REST endpoint also returns `seq`, but is a bounded recent-history endpoint (up to 1,000 records for non-Spot categories) and documents no historical date-range or cursor parameter. It does not backfill the historical archives.

## Decision

**Reject this dataset as evidence for the currently required deterministic historical trade/book synchronization gate.** It is a useful candidate for a separate, prospective research dataset only if the raw trade messages or another immutable published table can be shown to preserve each trade's exchange-provided `seq` and its provenance. Do not join by nearest timestamp, receive-time order, trade ID, or book update ID.

The license is CC BY-NC-SA 4.0, so any future use must remain compatible with non-commercial research and the share-alike terms. Dataset coverage and quality summaries are self-reported by the recorder author; they are not independent validation of every event.

## Preservation / prohibited actions

- Project 2 remains PAPER-only.
- No exchange credentials, account access, live orders, funds, paid data, new dependencies, or local runtime changes.
- No dataset or archive files downloaded or opened in this cycle.
- The 2026-12-30 holdout remains locked; 2026-12-31 remains data-quality-only.
- No strategy tuning, market calculations, markout, execution simulation, or profitability claim.
- Historical schema/RPI and research-source approval gates remain open.
- Draft/unmerged; stacked on Project 2 cycle 290 (#889). No merge to `main`.

## Next admissible gate

Inspect whether the dataset publishes any raw Bybit trade-message table or immutable event envelope that includes the original per-trade `seq`. If not, close this candidate for synchronized analysis and continue searching for a source that preserves the same matching-engine cross-sequence on both trade and book events. Any sample inspection requires a separately approved, non-holdout date and a pinned dataset revision first.
