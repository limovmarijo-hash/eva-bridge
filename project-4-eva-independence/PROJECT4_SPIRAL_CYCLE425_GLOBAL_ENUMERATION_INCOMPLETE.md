# Slobodna Eva — Spiral cycle 425: fail closed on incomplete global UIA inventory

## Trigger

Cycle 424 prevented a positive Edit-to-Document inventory binding when the bounded Document list reached its 20-item cap. A follow-up review found a second incompleteness path: the global UIA tree traversal can stop early at its 2,000-node budget or after a provider/enumeration failure while fewer than 20 Documents have been observed. The cycle-424 predicate did not include that global truncation flag, so the diagnostic binding could still be marked positive from a partial inventory.

## Narrow read-only correction

- Treat either the 20-Document cap or `$enumerationTruncated` as an incomplete Document inventory.
- Reuse the existing `document_inventory_truncated` output field; no schema expansion is needed.
- Keep exact-one RuntimeId matching, same-process matching, complete ancestry, and non-empty RuntimeId requirements.
- Keep the existing route-level `uia_enumeration_truncated` behavior.
- Do not promote any RuntimeId to conversation identity or send authority.

## Verification

Add a source-contract regression proving that the global traversal-completeness decision is made after the pending-node check and before Edit-to-Document matching, and that the same incomplete-inventory guard remains in the positive binding predicate. Exact-head CI must pass all six jobs, including PowerShell 7 and Windows PowerShell 5.1 parsing.

## Preservation

Read-only diagnostic code and tests only. No UI focus, typing, Enter, navigation, message access, raw URL output, or local runtime execution. No stable Bridge, scheduler, Chrome session, SQLite, Ollama or installed-file changes. No Project 2 changes, credentials, paid services or new dependencies. Draft/unmerged; stacked directly on Project 4 Spiral cycle 424 (#878). No merge to `main`.
