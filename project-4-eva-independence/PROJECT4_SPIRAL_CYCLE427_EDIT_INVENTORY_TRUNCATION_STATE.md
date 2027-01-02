# Slobodna Eva — Spiral cycle 427: expose Edit inventory truncation state

## Trigger

Cycle 426 exposes when the retained Edit list reaches its independent 40-control cap. Review found a second incompleteness condition: the shared UIA tree walk can stop early at its global node budget or a provider/enumeration failure even when fewer than 40 Edit controls have been retained. The existing top-level `enumeration_truncated` field exposes that fact, but downstream consumers would otherwise need to combine two fields correctly.

## Narrow diagnostic correction

- Add `edit_inventory_truncated`, true when either the global UIA traversal was truncated or the Edit inventory reached its existing 40-control cap.
- Keep `edit_inventory_at_capacity` as the narrower cap-only signal from cycle 426.
- Do not change traversal, caps, UIA access, ancestry matching, route classification, or identity/send decisions.
- Keep `thread_identity_verified` and `send_authorized` hard-coded false.

The new field means the retained Edit inventory cannot be treated as complete. It does not claim that additional Edit controls definitely exist, identify a composer, or establish conversation identity.

## Verification

Add a source-contract regression requiring the combined expression to be serialized exactly once and preserving both safety flags. Exact-head CI must pass all six Project 4 jobs, including PowerShell 7 and Windows PowerShell 5.1 parsing.

## Preservation

Read-only diagnostic output, regression and documentation only. No UI interaction, focus, typing, Enter, navigation, message access, local runtime, Bridge, scheduler, Chrome session, SQLite, Ollama or installed-file changes. No Project 2 changes, credentials, paid services or new dependencies. Draft/unmerged, stacked directly on Project 4 Spiral cycle 426 (#881). No merge to `main`.
