# Slobodna Eva — Spiral cycle 435: bind provider errors to fail-closed truncation

## Trigger

Cycle 434 proves that the global enumeration truncation flag is monotonic, but its broad assignment-count assertion does not independently bind each TreeWalker failure point to that flag. A future edit could leave the count intact while weakening one provider-error catch branch.

## Narrow change

- Add a source-contract regression for the element Current-property read, first-child lookup, and next-sibling lookup.
- Require each global-walk provider failure boundary to set `$enumerationTruncated = $true`.
- Require child and sibling lookup failures to clear the affected child reference, preventing traversal from continuing with an invalid element.
- Leave production PowerShell, UIA access, traversal behavior, output fields, identity checks and send-safety flags unchanged.

Test and documentation only. No UIA access, UI interaction, message access, focus, typing, Enter, navigation, local runtime, Bridge, scheduler, Chrome/UIA session, SQLite or Ollama changes. `thread_identity_verified` and `send_authorized` remain false.

## Verification

Require all six exact-head Project 4 CI jobs: Windows junction/PowerShell coverage and Python 3.10–3.14 unit/CLI checks. Do not mark verified until all six pass on the final head.

## Preservation

No Project 2 changes, credentials, paid services or new dependencies. Draft/unmerged, stacked directly on Project 4 Spiral cycle 434 (#898). No merge to `main`.
