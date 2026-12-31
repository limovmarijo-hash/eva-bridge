# Project 2 — cycle 159: independent ts and cts event-context targets

Cycle 157 retained one event window selected from the maximum-age `ts` trade and used it for both book clocks. The audit computes independent maximum-age observations for `ts` and `cts`; those maxima can differ on other days or datasets. Reusing the `ts` target could therefore leave the actual `cts` outlier unexplained.

This cycle builds a separate bounded context for each clock's own maximum-age trade match and timestamp. Identical targets share an in-memory extraction to avoid duplicate archive scans. A synthetic regression uses distinct trade match IDs and timestamps for `ts` and `cts`, and verifies that each clock receives its own trade and book context.

The real 2026-12-15 and 2026-12-17 reports currently have the same maximum-age trade match and timestamp for both clocks, so their previously recorded findings are unchanged. This generalizes the diagnostic for future inputs; it does not change matching, freshness limits, strategy or trading behavior.

PAPER/research-only. No live trading, credentials, paid services, new dependencies or local runtime changes. Draft/unmerged; stacked on Project 2 cycle 158, not `main`. Exact-head Python 3.10–3.14 and Windows CI required.
