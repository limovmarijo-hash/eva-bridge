# Project 2 — 2027-01-01: Bybit Linear archive listing recheck

## Scope and safety

Historical/PAPER-only. This is a source-availability audit, not a market-data analysis. No live orders, funded activity, trading credentials, holdout access, strategy tuning or PnL calculations.

## Correct market/source checked

The current cycle-251 preregistration (#808) specifies **Bybit Linear BTCUSDT and SOLUSDT**, not Spot. Rechecked the matching official public order-book directory indexes:

- BTCUSDT Linear: https://quote-saver.bycsi.com/orderbook/linear/BTCUSDT/
- SOLUSDT Linear: https://quote-saver.bycsi.com/orderbook/linear/SOLUSDT/

Both opened directory listings show daily `ob200.data.zip` entries through **2026-12-31**. In particular, both symbols list the complete preregistered training dates **2026-12-26, 2026-12-27, 2026-12-28 and 2026-12-29**. Both also list 2026-12-30 and 2026-12-31. The 2026-12-30 candidate holdout remains locked; 2026-12-31 remains data-quality-only. Listing presence is not proof of successful download, integrity or usable sequence continuity.

Exact training archive URLs:

| UTC date | BTCUSDT Linear | SOLUSDT Linear |
|---|---|---|
| 2026-12-26 | https://quote-saver.bycsi.com/orderbook/linear/BTCUSDT/2026-12-26_BTCUSDT_ob200.data.zip | https://quote-saver.bycsi.com/orderbook/linear/SOLUSDT/2026-12-26_SOLUSDT_ob200.data.zip |
| 2026-12-27 | https://quote-saver.bycsi.com/orderbook/linear/BTCUSDT/2026-12-27_BTCUSDT_ob200.data.zip | https://quote-saver.bycsi.com/orderbook/linear/SOLUSDT/2026-12-27_SOLUSDT_ob200.data.zip |
| 2026-12-28 | https://quote-saver.bycsi.com/orderbook/linear/BTCUSDT/2026-12-28_BTCUSDT_ob200.data.zip | https://quote-saver.bycsi.com/orderbook/linear/SOLUSDT/2026-12-28_SOLUSDT_ob200.data.zip |
| 2026-12-29 | https://quote-saver.bycsi.com/orderbook/linear/BTCUSDT/2026-12-29_BTCUSDT_ob200.data.zip | https://quote-saver.bycsi.com/orderbook/linear/SOLUSDT/2026-12-29_SOLUSDT_ob200.data.zip |

## Acquisition attempt and evidence boundary

Attempted direct retrieval of the 2026-12-26 BTCUSDT archive from this execution environment. The browser retrieval could display the directory indexes but could not open the ZIP object; the container network attempt failed DNS resolution for `quote-saver.bycsi.com`. This is an environment-level retrieval failure, not evidence that the listed archive is absent or corrupt.

- Training ZIPs downloaded in this run: 0
- SHA-256 checksums verified: 0
- ZIP CRC/member/schema checks: not run
- Rows/messages analyzed: 0
- Sequence continuity / gap / duplicate checks: not run
- BTC/SOL synchronized book replay or markouts: not run
- Holdout accessed: no
- Positive net expectancy established: no

## Decision and next gate

The source-index availability blocker is narrowed: the required four-day Linear BTC/SOL training window is visibly listed for both symbols. The remaining blocker is byte-level acquisition from a network environment that can resolve and retrieve the official archive host. Once actual bytes are obtained, bind each archive to its exact URL and symbol/date, record byte size and SHA-256, inspect ZIP CRC and members, validate message schema/timestamps/snapshot-delta sequence continuity, duplicates and gaps, then verify synchronized book state before any preregistered training-only markout.

Do not change the preregistered dates, latency/horizon grid, 24 bp hurdle, controls or locked holdout in response to this source-availability check. No strategy result or profitability claim follows from a directory listing.

## Change scope

Documentation only. No production code, local runtime, trading behavior, dependencies, credentials or market data changed. Historical/PAPER only.
