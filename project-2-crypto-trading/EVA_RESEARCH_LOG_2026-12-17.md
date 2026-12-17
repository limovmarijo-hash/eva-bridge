# EVA Crypto Research Log — 2026-12-17

## Scope and prior-artifact audit
PAPER-only. No live orders, funded activity, trading credentials, or spending.

Fetched the current GitHub `PROJECT2_CONTEXT.md`, `EVA_RESEARCH_LOG_2026-12-16.md`, and `eva_settled_funding_ledger_v2.py`. Also inspected the Library's original TICK 1.0/1.1 source, TICK 1.2 source, 2026-11-26 audit, and 2026-12-06 replay log.

Confirmed baseline status:
- TICK 1.0/1.1 price-only uptick/fixed-target results remain exploratory and invalid as edge evidence. The 1.0 boundary carried previous_price; 1.1 fixed that but did not make execution realistic. The short holdout was exposed to five targets, every test row ended with an open position, and no spread/queue/latency model existed.
- TICK 1.2 fixed previous-price reset, but the wider project audit also found the need to reset all portfolio state at the test boundary. No old TICK PnL is promoted.
- TICK 1.4 is a helper/smoke layer, not a backtest engine; its signed base quantity is not signed quote notional.
- The Bybit replay guard and later claimed versions are not certified against a real historical L2 archive. Synthetic tests are not exchange replay validation.
- Funding ledger v2 computes linear-contract funding cashflow from supplied base quantity, mark and rate. Its tests validate arithmetic only; it does not establish that the mark came from the correct exchange endpoint/time.

## New source-level finding: F1 mark-price provenance differs by venue
Verified against current official API documentation on 2026-12-17:

1. Binance USD-M `GET /fapi/v1/fundingRate` returns `symbol`, `fundingRate`, `fundingTime`, and `markPrice` associated with the funding fee charge. This is the preferred direct source for Binance's settlement mark in the funding-history record. It returns rows in ascending order and supports paginated time ranges.
   Source: https://developers.binance.info/en/docs/catalog/core-trading-derivatives-trading-usd-s-m-futures/api/rest-api/market-data

2. Bybit `GET /v5/market/funding/history` returns `symbol`, `fundingRate`, and `fundingRateTimestamp`; it does **not** return a mark price in that response.
   Source: https://bybit-exchange.github.io/docs/v5/market/history-fund-rate

3. Bybit separately exposes `GET /v5/market/mark-price-kline`, with OHLC mark-price candles and millisecond start timestamps. The endpoint returns bars in reverse start-time order. A one-minute candle whose end coincides with a funding timestamp can provide a close-based approximation, but the API schema does not establish that this close is the exact instantaneous settlement mark.
   Source: https://bybit-exchange.github.io/docs/v5/market/mark-kline

### Consequence for existing v2 ledger
The v2 `FundingEvent.mark_price` is an unproven caller-supplied value. It has no source, observation timestamp, or exact/approximate status. Therefore a Bybit funding row must not be passed to v2 with a guessed mark and then described as exact settled cashflow.

### Revised F1 data contract
- Binance: retain the funding-history `markPrice` field directly, with original response row and timestamp.
- Bybit: retrieve funding history and mark-price candles separately. Join only to the 1-minute mark candle whose end timestamp equals the funding timestamp; store candle start, candle end, close, and join method. Label this `minute_close_proxy`, never `exact_settlement_mark`.
- For strict cross-venue comparison, either exclude Bybit rows from exact-settlement cashflow statistics or report a separate proxy sensitivity. Do not mix exact Binance marks and approximate Bybit marks without an explicit quality flag.
- Preserve the native funding timestamp, rate, contract category, symbol, venue, interval-hours metadata, and API retrieval timestamp.
- Funding cashflow remains separate from basis PnL, execution costs, collateral, liquidation and legging risk.

## Fresh literature/evidence note
A live Binance BTC perpetual market-making experiment reported a negative relationship between maker fill likelihood and post-fill returns, illustrating that fills are selected and cannot be treated as random passive executions. This supports modelling queue position and adverse selection separately; it does not provide a directly transferable retail strategy or audited profit claim.
Source: Albers et al., *The Market Maker's Dilemma*, SSRN 5074873 (posted 2025-02-12; revised 2025-11-22): https://papers.ssrn.com/sol3/Delivery.cfm/5074873.pdf?abstractid=5074873

## Retrieval / execution status
Attempted to open the live public Bybit and Binance funding-history REST URLs through the available retrieval route; both were inaccessible via that route. No raw API response, funding rows, mark-price candles, or market dataset was obtained. No checksum, data coverage, cross-venue join, backtest, markout or PnL was computed. No strategy result is claimed.

## Next falsification/data step
Obtain actual Binance and Bybit BTCUSDT/SOLUSDT funding histories for at least six months, plus Bybit 1-minute mark-price klines and venue-specific instrument funding intervals. Validate pagination, duplicate/missing settlement timestamps, timestamp equality for the Bybit proxy join, and symbol/contract metadata. Report exact-mark and proxy-mark results separately. Only then add synchronized executable bid/ask histories, basis changes and four-leg entry/exit costs to F1.

## Decision
No candidate promoted. H1, M1 and F1 remain separate hypotheses. The highest-value current work is data provenance and correct settlement-mark alignment, not another parameter sweep.
