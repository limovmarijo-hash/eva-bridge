# Project 2 — cycle 242: require trade match identifiers

## Independent audit finding
The daily Bybit Linear trade audit requires the trdMatchID column in the CSV header, and later uses that identifier to locate max-age trades and build bounded event contexts. However, row-level validation did not reject an empty, whitespace-only, or absent trdMatchID value. Such a row could count as valid trade activity while its event could not be independently located by the context audit.

## Isolated correction
- Require a non-empty string trdMatchID for every row belonging to the requested symbol.
- Count missing identifiers explicitly in missing_trade_match_ids and include them in invalid_rows, so the existing archive acceptance gate fails closed.
- Continue excluding foreign-symbol rows from the requested symbol's match-ID metric.
- Add synthetic tests for empty, whitespace-only, valid, and foreign-symbol rows.

## Verification
Dedicated exact-head CI compiles the audit, runs the existing cycle 235–237 replay/activity regressions and the new cycle-242 tests, then downloads and audits the already-validated 2026-12-31 BTCUSDT and SOLUSDT public Bybit Linear trade + ob200 archives using the hardened row contract. Both JSON reports must be inspected independently. This re-audit validates the new code against real archives; it does not add a new training day or touch the 2026-12-30 holdout.

## Scope and safety
Historical/PAPER-only. One row-level provenance check, one synthetic test module, one cycle note, and dedicated CI. No account endpoints, credentials, live orders, funded activity, paid data, new dependencies, strategy changes, fees, trading behavior, or local runtime changes. Draft/unmerged; stacked directly on Project 2 cycle 241 (#769). No merge to main.
