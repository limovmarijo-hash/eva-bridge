# Project 2 — cycle 80: quantify quote age and freshness sensitivity

## Objective

The verified three-day cycle 78 report compares trades with the immediately preceding reconstructed visible book using `cts <= trade timestamp`. That is a descriptive clock alignment, not proof that the quote remained fresh at a trade's matching instant. This cycle adds quote-age diagnostics using the same selected book event and the same cts clock.

## Isolated increment

- For each matched trade, calculate nonnegative quote age in milliseconds as trade timestamp (converted to milliseconds) minus the latest applied book event's `cts`.
- Report per-side mean and maximum observed quote age.
- Recompute exact opposite-side price presence, exact best-price equality, and at-or-beyond-best counts for nested freshness windows of 10, 50, 100, 250, 500, and 1,000 ms.
- Aggregate raw counts across days before calculating percentages; never average daily percentages.
- Keep the existing all-trade descriptive metrics unchanged for comparability.

## Interpretation limits

Quote age is a feed-clock freshness proxy based on public archive timestamps. It is not exchange matching latency, queue position, executable liquidity, a fill, or profitability evidence. The freshness windows are sensitivity cuts, not empirically validated execution thresholds. Historical/PAPER only.

## Safety boundary

No strategy or matcher execution decisions, accounts, credentials, live orders, secrets, paid services, new dependencies, or local Lenovo/EVA runtime changes. Exact-head Python 3.10–3.14 and Windows CI plus a fresh three-day archive run are required before treating the metrics as verified. Draft/unmerged; stacked on Project 2 cycle 79, not main.
