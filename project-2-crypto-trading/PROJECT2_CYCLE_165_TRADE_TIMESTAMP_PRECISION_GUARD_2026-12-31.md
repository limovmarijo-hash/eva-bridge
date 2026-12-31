# Project 2 — cycle 165: reject lossy trade timestamp conversion

Cycle 164 converts public trade archive timestamps from decimal seconds to integer milliseconds with `int(value * 1000)`. That silently truncates a timestamp carrying sub-millisecond precision. The archive's intended precision must not be guessed by discarding data.

This cycle makes conversion fail closed unless the decimal timestamp maps exactly to an integer millisecond. Add a synthetic regression for a BTCUSDT timestamp of 1.0001 seconds, which previously truncated to 1000 ms. Existing valid millisecond-aligned timestamps remain unchanged.

This is a data-integrity guard only. It does not change archive selection, gap boundaries, trade counts, replay matching, strategies, fees, slippage, or trading behavior. PAPER/research-only. No live trading, credentials, paid services, new dependencies or local runtime changes. Draft/unmerged; stacked on Project 2 cycle 164, not `main`.

Validation required on the exact head: Python 3.10–3.14, Windows, existing archive scans, and the new precision regression. If a public archive actually uses sub-millisecond timestamps, the scanner will now surface that explicitly rather than silently round or truncate them.
