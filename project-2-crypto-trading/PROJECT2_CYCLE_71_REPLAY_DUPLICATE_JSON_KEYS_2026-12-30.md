# Project 2 — cycle 71: reject duplicate JSON keys in snapshot/delta replay

## Independent finding

Cycle 70 hardened the replay event schema and state-mutation order, but its JSON decoder still used the default `json.loads()` behavior. Duplicate object keys therefore remained ambiguous in the separate snapshot/delta path: Python silently retained the last decoded value. Conflicting `type`, `data`, or nested symbol keys could alter which event the replay interpreted.

## Isolated correction

- Reuse the standard-library `object_pairs_hook` mechanism to reject duplicate decoded keys at every JSON object depth.
- Count duplicate-key records as parse errors and continue with later valid records.
- Keep the strict behavior local to the snapshot/delta replay parser; no strategy, matcher, or daily-audit behavior changes.

## Regression

- Reject duplicate top-level `type` keys.
- Reject nested duplicate symbol keys, including escaped-equivalent spelling (`s` and `\\u0073`).
- Prove the escaped spelling is valid JSON and decodes to the same key before testing rejection.
- Verify valid BTCUSDT snapshot/delta/snapshot events after malformed lines still reconcile exactly and retain their clock observations.

## Scope and safeguards

Historical/PAPER-only order-book reconstruction. No strategy changes, live trading, credentials, paid data, secrets, new dependencies, or local Lenovo changes. Invalid input remains counted and the replay remains fail-closed.

Draft/unmerged; stacked on Project 2 cycle 70, not main.
