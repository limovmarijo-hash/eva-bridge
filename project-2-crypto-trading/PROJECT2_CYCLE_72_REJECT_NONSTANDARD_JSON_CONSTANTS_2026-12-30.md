# Project 2 — cycle 72: reject non-standard JSON numeric constants

## Independent finding

Cycle 71 rejects duplicate decoded object keys in snapshot/delta replay, but Python's default JSON decoder still accepts the non-standard JavaScript constants `NaN`, `Infinity`, and `-Infinity`. Such tokens can appear in otherwise unused extension fields and evade the replay's field-specific numeric checks, even though they are not valid JSON.

## Isolated correction

- Add a `parse_constant` hook local to the snapshot/delta replay parser.
- Reject all three non-standard constants as parse errors before any event can affect replay state.
- Preserve duplicate-key rejection and all existing event-schema/state-mutation rules.
- Add a regression that injects each constant into an extension field between a valid snapshot, delta, and next snapshot, then verifies exact reconciliation and unchanged clock/sequence observations.

## Scope and safeguards

Historical/PAPER-only. No strategy changes, live trading, credentials, paid data, secrets, new dependencies, or local Lenovo changes. Invalid input remains rejected; later valid events continue to be processed. Draft/unmerged; stacked on Project 2 cycle 71, not main.
