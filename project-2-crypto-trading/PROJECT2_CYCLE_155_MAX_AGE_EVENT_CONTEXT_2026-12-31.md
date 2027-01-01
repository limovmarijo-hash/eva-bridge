# Project 2 — cycle 155: expose maximum-age event context

Cycle 154 documented two large preceding-book-age observations but the aggregate report did not preserve the exact trade timestamp, preceding book timestamp, or trade-match identifier that produced each maximum.

This cycle adds those three diagnostic fields independently for the transport `ts` and exchange `cts` clocks. The streaming audit still uses the same preceding-message matching rule and does not change trade/book attribution, thresholds, replay, strategy, fills, fees, slippage, or trading behavior. A focused unit test proves that each clock reports its own correct maximum-age trade and preceding book event.

The additional fields are evidence locators for the next event-level inspection. They do not determine why an interval is long and do not establish a freshness SLA.

PAPER/research-only. No exchange accounts, orders, funds, credentials, secrets, paid services, new dependencies or local Lenovo/EVA runtime changed. Draft/unmerged; stacked on Project 2 cycle 154, not `main`. Exact-head Python 3.10–3.14 and Windows CI required.
