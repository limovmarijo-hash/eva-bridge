# Project 2 — cycle 161: require both cache-key identity fields

Cycle 160 proves that identical ts/cts targets share one bounded extraction and that an incomplete clock target is omitted. This cycle locks down the complete cache identity: both the target timestamp and trade-match identifier must participate.

Two synthetic cases cover the collision boundaries independently:
- Same timestamp, different match IDs: extract distinct trade and book contexts.
- Same match ID, different timestamps: extract distinct trade and book contexts.

Both extraction boundaries are mocked. No network, archive, exchange account, or live trading path is used. Diagnostic/test-only; no matching, strategy, thresholds, fills, fees, slippage, or runtime behavior changes.

PAPER/research-only. No credentials, paid services, new dependencies or local Lenovo/EVA runtime changes. Draft/unmerged; stacked on Project 2 cycle 160, not main. Exact-head Python 3.10–3.14 and Windows CI required.
