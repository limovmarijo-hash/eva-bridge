# EVA Crypto Research Log — 2026-12-10 (follow-up)

## Prior-artifact inspection
Reviewed the committed 2026-12-10 log, Project 2 source tree, TICK 1.4 source, historical TICK audit, and Bybit replay guard v5 plus its 11-test suite. No prior result was rerun or relabeled as market evidence.

## New code defect and patch
v5's delta application rejects duplicate keys in snapshots but not within an individual delta side. Repeated same-price rows would be applied sequentially (last row wins), making malformed/ambiguous input silently alter reconstructed state.

Added:
- `eva_bybit_book_replay_guard_v6.py`
- `test_eva_bybit_book_replay_guard_v6.py`

v6 inherits v5 fail-closed quarantine and rejects duplicate price keys independently within bid and ask delta arrays. Tests cover duplicate bid, duplicate ask, distinct-level application, quarantine, and fresh-snapshot recovery.

**Execution status:** files were committed to GitHub. This automation runtime did not provide a local Python execution session for these new files, so the v6 tests are authored but NOT claimed as executed or passed. v5's prior 11/11 synthetic test result remains only the result recorded in the previous log.

## Bounded-depth limitation
v5/v6 retain only the best `max_levels` levels (default 50). This is not a full-depth book. Derived depth imbalance, microprice extensions, and market-impact estimates must disclose the retained levels and cannot infer liquidity outside the captured band. A top-N truncation can lose off-band levels that later become relevant unless the upstream feed/archive provides sufficient depth or the reconstruction retains all received levels.

## Historical-data access finding
Official Bybit recent-trade documentation says archived historical trades can be downloaded from the website and exposes taker side, execution ID, millisecond time and cross-sequence. It does not prove a synchronized historical L2 archive exists for the same interval. The official REST order-book endpoint returns snapshots and explicitly excludes RPI orders; it is not a historical event archive.

The previously inspected public Bybit Spot BTCUSDT directory listed daily trade CSV.GZ files through 2026-12-09. The compressed payload could not be brought into this runtime during the earlier attempt. Therefore no byte count, SHA-256, CRC, row count, coverage, gap report, or trade replay is claimed here.

Third-party listings advertise downloadable Bybit L2 archives from mid-2025, but these are not exchange-authenticated provenance. They may be investigated as candidate sources only; require independent byte/hash/schema/sequence validation and comparison to official live protocol examples before use.

## New literature / execution implications
- A 2025 live Binance BTC perpetual market-making study reports a fill-probability versus post-fill-return trade-off; more likely fills can be associated with worse post-fill outcomes. This supports modeling queue position and adverse selection jointly, not assuming maker fills earn the spread. Preprint provenance: SSRN, https://ssrn.com/abstract=5074873.
- A 2026 study of order-flow toxicity in BTC/USDT and ETH/USDT perpetuals on Bybit reports roughly 31.08m second-level observations per asset and walk-forward features built from prior-second data. It is a useful candidate feature-design reference, but not proof that its detector yields positive net trading PnL. Preprint/published-paper metadata: https://papers.ssrn.com/sol3/Delivery.cfm?abstractid=6344338.
- Verified exchange data fields: Bybit recent trades expose taker side, execId, time and seq; REST book gives snapshot levels, ts/u/seq/cts, while excluding RPI. Official docs: https://bybit-exchange.github.io/docs/v5/market/recent-trade and https://bybit-exchange.github.io/docs/v5/market/orderbook.

## Strategy decision
No market dataset was downloaded or checksum-verified in this follow-up. No conditional markout, simulated fill, PnL, walk-forward, or holdout was computed. H1 remains a hypothesis. The next highest-value step is to obtain a bounded official Bybit trade archive payload for BTCUSDT and SOLUSDT, validate gzip CRC/schema/IDs/timestamps, then seek a matching L2 archive. If no matching event archive is verifiable, run a separately labeled trade-only conditional-markout study and do not infer spread, queue or fills.

Old TICK results remain exploratory/invalid as edge evidence: open end-of-test positions, same-short-holdout target comparison, no proper walk-forward, and no executable order-book model. TICK 1.4 signed imbalance is base-quantity imbalance, not signed quote notional; its parser also maps any non-'true' maker flag to aggressive-buy rather than rejecting malformed values.

No strategy has passed net-of-costs out-of-sample and forward PAPER validation. No profitability claim.
