# Project 2 — cycle 175: reject empty and padded trade symbols

## Finding

Cycle 174 rejects CSV rows with surplus or missing cells before applying the BTCUSDT filter. A row can still have the correct number of columns while its symbol cell is empty or whitespace-padded; such a row is silently treated as a foreign symbol and skipped.

## Change

Validate that every trade row has a non-empty, whitespace-normalized symbol before filtering for BTCUSDT. Keep valid non-BTC symbols skippable. Add synthetic gzip CSV regressions for empty, whitespace-only, and padded symbol cells.

## Verification

Exact-head CI runs the bounded scanner unit tests on Python 3.10–3.14 and Windows. Tests use temporary synthetic gzip files; no public archive is downloaded again.

## Scope and limits

PAPER/research-only. No strategy, replay matching, fees, slippage, order simulation, live trading, credentials, paid services, new dependencies or local runtime changes. Historical outlier windows remain non-representative and do not establish predictive edge.

Draft/unmerged; stacked directly on Project 2 cycle 174 (#599), not `main`. No merge to `main`.
