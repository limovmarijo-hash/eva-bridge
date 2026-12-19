# EVA Crypto Research Log — 2026-12-19

## Prior-artifact audit
Before new work, fetched the current public `PROJECT2_CONTEXT.md`, the 2026-12-18 log, `eva_funding_position_replay_v1.py`, and `eva_settled_funding_ledger_v2.py` from the default GitHub branch.
- Context blob SHA: `31760a473b80dde8d266af8b4d816e05239a10d9`.
- Funding position replay v1 source was inspected in full. It resolves the latest strictly-prior full signed-position snapshot, with a default five-minute freshness gate. It is not a fill-event position reconstruction.
- Reconfirmed historical TICK 1.0/1.1 findings from the context: v1.1 carries `previous_price` across the train/test boundary; v1.0 positive target rows contain only 9–16 closed trades and end with open positions. These are exploratory/invalid as evidence of edge. TICK 1.4 is a helper/demo, not a complete simulator; malformed aggressor flags, numeric validation and chronology defects were previously identified. H1/M1/F1 remain separate hypotheses.
- Existing funding position replay v1 and ledger v2 were reviewed; no changes were made to the user's prior artifacts.

## New source/provenance work
Checked current official Binance public-data documentation and the official historical-data access notes:
- Binance Vision publishes daily/monthly public archives. Its Spot aggTrades schema includes aggregate ID, price, quantity, first/last trade IDs, timestamp, buyer-maker flag and best-match flag. Spot timestamps from 2025-01-01 are microseconds; do not assume the same timestamp unit for USD-M futures files. Official repository: https://github.com/binance/binance-public-data
- The official Binance downloader documentation explicitly supports selecting USD-M futures (`um`), symbols, start/end dates and checksum downloads. This gives a reproducible path for BTCUSDT/SOLUSDT futures aggTrades rather than repeatedly probing recent-trades REST endpoints: https://github.com/binance/binance-public-data/tree/master/python
- Binance documents public historical trades/aggTrades and public market-data-only endpoints; public trade archives do not include executable bid/ask or queue state. Source: https://developers.binance.me/en/docs/products/spot/faqs/market_data_only
- Critical L2 access distinction: Binance's historical order-book dataset is not equivalent to the public trade archive. Binance states historical order-book downloads require a whitelisted futures account/API access; the repository's L2 retrieval instructions specify a Futures account and whitelist, requests shorter than seven days, and potentially hours to generate a link. Sources: https://www.binance.com/en/blog/futures/421499824684901131 and https://github.com/binance/binance-public-data (historical order-book instructions / data docs).
- Therefore the immediately obtainable public path is trade/aggTrade + kline/funding data, not guaranteed full-depth historical L2. Do not label trade-only markouts as OFI, microprice, queue position or executable passive fills.

## Market-microstructure research note
A 2024 SSRN study of Bitcoin order flow across Coinbase and Binance reports that limit-order submissions and cancellations occur more frequently than market orders and make a larger aggregate contribution to price discovery; cross-venue integration can break down at high frequency. This supports studying quote/cancel activity and venue lead-lag, but does not itself establish a tradable net edge or disclose a profitable firm's rules: https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4867599.
A 2019 peer-reviewed crypto order-flow study using BitMEX XBTUSD reports trade-flow imbalance explains contemporaneous price changes better than aggregate OFI over its sample, with strong dependence on aggregation interval and comparatively thin depth/update rates: https://doi.org/10.1007/s42521-019-00007-w. This is a candidate feature rationale, not transferable BTCUSDT/SOLUSDT OOS proof. It motivates testing signed aggressive quote notional against book-event OFI as competing signals, with distinct horizons and explicit costs.

## Data acquisition attempt and exact limitation
- Attempted to open the official Binance Vision daily USD-M futures aggTrades ZIPs for BTCUSDT and SOLUSDT dated 2026-12-18 through the available web retrieval layer. Both archive URLs were inaccessible through that layer.
- Attempted direct public Binance USD-M funding-history and Bybit funding-history REST URLs through web retrieval; both returned inaccessible/internal-error responses.
- No ZIP, CSV, checksum, API row, timestamp coverage or market record was downloaded. No data completeness claim, market replay, markout, backtest, walk-forward, PnL or strategy performance result is reported.
- Container download was not completed: the runtime required a URL to be opened first; after the web layer rejected the archive URLs, no file was retrieved. This is a tooling/access limitation, not evidence that Binance's archive itself is unavailable.

## Decision / next falsification gate
1. Prefer the official Binance Vision USD-M daily/monthly `aggTrades` route for BTCUSDT and SOLUSDT, with the official downloader's checksum option. Start with one UTC day per symbol, record exact market type, archive name, checksum, timestamp unit and observed ID/time continuity. Do not infer L2 from trades.
2. Run signed aggressive quote-notional conditional markouts at predeclared horizons (e.g. 1s, 5s, 30s) using only events available at signal time. Include bid/ask spread stress and taker-fee scenarios; compare against time-matched no-signal and random-entry controls. This is a trade-tape hypothesis test only.
3. Separately investigate historical L2 eligibility. Unless a legitimately accessible dataset is obtained and its snapshot/delta sequence validated, keep OFI, microprice, queue and market-making tests blocked. Do not request or use trading permissions; any data-access route must remain public/read-only or otherwise explicitly data-only.
4. Keep F1 on hold until actual settled funding rows and defensible settlement-mark provenance are acquired. The current funding-position resolver uses snapshots, not fill-event reconstruction; its five-minute freshness rule is a software guard, not a proven exchange convention.
5. For professional strategy reconstruction, retain the evidence hierarchy: audited/credible track record or exchange-verifiable history first; peer-reviewed empirical mechanism second; firm disclosure/interview only for operational principles; influencer screenshots and self-reported win rates are not evidence. Current literature supports market-microstructure hypotheses, not a verified replicable professional PnL stream.

## Status
No code or old experiment was overwritten. No new dataset was obtained. No strategy is validated or declared profitable. PAPER/historical research only; no live orders, funded activity or trading API secrets.
