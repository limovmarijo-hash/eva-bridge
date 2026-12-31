# Project 2 — cycle 153: test multi-day trade and cts boundary failures

PAPER/research-only test extension for the existing multi-day public archive audit. Add two negative regressions: adjacent daily trade archives must reject a repeated/equal trade timestamp, and an exchange `cts` regression must fail even when transport `ts` remains monotonic. The existing exact repeated order-book boundary event remains allowed by the established test.

Test-only. No audit implementation, replay/matching logic, strategy, thresholds, fills, fees, slippage, trading behavior, exchange accounts, orders, funds, credentials, secrets, paid services, new dependencies or local Lenovo/EVA runtime changed. No archive download or market-data/profitability claim is made by this test-only change.

Draft/unmerged; stacked on Project 2 cycle 152, not `main`. Exact-head Python 3.10–3.14 and Windows CI required.
