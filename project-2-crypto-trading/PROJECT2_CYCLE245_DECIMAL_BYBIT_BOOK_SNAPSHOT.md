# Project 2 — cycle 245: exact-decimal Bybit book snapshot features

## Finding and scope

The existing Bybit standard-book replay guard and snapshot feature adapter preserve book prices and quantities as binary floats. The current executable-side markout training gate was closed as no-go in cycle 244; this cycle does not reopen that strategy decision or change trading behavior.

Before future order-book feature research, preserve exchange price/size strings exactly at the snapshot boundary. A separate Decimal snapshot parser is safer than silently changing the existing float-based replay guard or its established callers.

## Implementation

- Add an identity-bound parser for one Bybit STANDARD order-book snapshot with exact topic, symbol and depth.
- Accept only raw decimal strings for prices and sizes; reject floats, non-finite/non-positive values, duplicate or misordered levels, crossed/locked top of book, invalid timestamps, update IDs and sequence types.
- Compute mid, spread, L1/depth imbalance, microprice and microprice displacement using Decimal arithmetic.
- Keep this module explicitly separate from delta replay, queue modelling, executable fills and profitability claims.

## Verification

A dedicated exact-head workflow compiles Project 2 and runs the existing Bybit regression suite plus the new Decimal snapshot tests on Windows and Python 3.10–3.14. Synthetic arithmetic/contract tests are not exchange-data validation or strategy evidence.

## Safety and decision boundary

Historical/PAPER research only. No account endpoints, credentials, live orders, funded activity, paid data, new dependencies, strategy tuning, holdout access, or local runtime changes. The no-go decision from cycle 244 remains in force. Draft/unmerged; stacked directly on Project 2 cycle 244 (#778). No merge to main.
