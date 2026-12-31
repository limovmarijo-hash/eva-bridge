# Project 2 — cycle 160: lock down independent event-context selection

Cycle 159 builds a separate bounded event window for each clock's maximum-age trade target and reuses an extraction only when both clocks identify the exact same timestamp and trade-match ID.

This cycle adds two focused contract regressions:
- Identical `ts` and `cts` targets invoke each bounded archive-context extractor only once while preserving both clock entries.
- An incomplete `cts` target is omitted rather than silently falling back to the valid `ts` target.

The tests patch the extraction boundary and use no network, real archive, exchange account, or live trading path. This is diagnostic/test-only; no matching, strategy, thresholds, fills, fees, slippage, or runtime behavior changes.

PAPER/research-only. No credentials, paid services, new dependencies or local Lenovo/EVA runtime changes. Draft/unmerged; stacked on Project 2 cycle 159, not `main`. Exact-head Python 3.10–3.14 and Windows CI required.
