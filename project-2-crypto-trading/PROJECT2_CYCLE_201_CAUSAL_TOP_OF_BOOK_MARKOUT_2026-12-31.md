# Project 2 — cycle 201: causal visible top-of-book markout study

## Objective

Extend the verified three-day BTCUSDT Bybit trade/L2 archive audit from descriptive price-presence into a causal event-study diagnostic. This is not a strategy, order simulator, fill model, or profitability claim.

## Event-time contract

For each valid trade with a preceding reconstructed book:
- retain the observed trade print, aggressor side, preceding-book quote age and entry spread;
- define horizons at 1 s, 5 s and 30 s after the trade timestamp;
- resolve each horizon only at the first subsequently applied book event whose matching-engine CTS is at or after the horizon deadline;
- use the future visible best bid as the liquidation-side quote for a Buy aggressor, and future visible best ask for a Sell aggressor;
- record actual quote delay beyond the horizon; leave observations unresolved if the end-of-day book stream never reaches the deadline;
- pool daily results by sums and resolved-trade counts, never by unweighted means of daily means.

A positive signed markout means the future visible liquidation-side quote moved favorably relative to the observed trade print. This is a conditional market-response diagnostic, not proof that the strategy could obtain the entry print, queue priority, displayed quantity, or exit.

## Cost scenario

Report gross markout and a separate illustrative net figure after 24 bps round-trip assumed costs: 10 bps fee plus 2 bps slippage per side. This is a fixed research stress assumption, not a complete execution-cost model. The observed entry trade print and future visible top-of-book quote are not guaranteed fills. Spread, market impact, queue, latency, hidden/RPI liquidity and position constraints remain limitations.

## Integrity and safety gates

- Reuse the existing three-day Bybit archive downloader and strict trade/book parser.
- Preserve existing CRC, schema, symbol, update-ID, sequence, snapshot, CTS and cross-day chronology checks.
- Any failed daily integrity gate keeps the overall run at REVIEW_REQUIRED.
- Synthetic unit tests cover future-event timing, both aggressor sides, unresolved horizons, default backward compatibility and weighted multi-day aggregation.
- Historical/PAPER only. No live orders, accounts, API credentials, paid data, new dependencies or local runtime changes.

## Verification

Pending exact-head CI and fresh three-day archive execution. Do not interpret markout outputs as profitability or promote a strategy.
