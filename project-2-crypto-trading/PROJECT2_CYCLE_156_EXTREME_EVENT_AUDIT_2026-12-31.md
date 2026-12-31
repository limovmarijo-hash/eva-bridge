# Project 2 — cycle 156: run event-context audit on both extreme-age days

Cycle 155 added exact maximum-age trade timestamps, preceding book timestamps, and trade-match identifiers for both transport `ts` and exchange `cts`. Inspection of the workflow revealed that its live archive job was gated to older branch names, so cycle 155's exact-head unit tests passed while the event-context code never ran against either observed outlier day.

This cycle makes the one-day archive audit date-selectable with strict ISO UTC date validation and explicitly runs it for 2026-12-15 and 2026-12-17, the two days with the largest preceding-book-age observations. The workflow retains both JSON reports as a short-lived artifact. It skips the unrelated seven-day integrity rerun for this targeted investigation.

The audit still uses the existing preceding-message matching rule. It does not change trade/book attribution, thresholds, freshness criteria, replay, strategy, fills, fees, slippage, or trading behavior. It records event locators only; the raw neighboring book/trade events must still be inspected before assigning a cause such as reset, initial gap, or coverage gap.

PAPER/research-only. No exchange accounts, orders, funds, credentials, secrets, paid services, new dependencies, or local Lenovo/EVA runtime changed. Draft/unmerged; stacked on Project 2 cycle 155, not `main`. Exact-head Python 3.10–3.14 and Windows CI required.
