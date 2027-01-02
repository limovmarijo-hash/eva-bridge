# Slobodna Eva — Spiral cycle 432: unique Document truncation assignment

## Trigger

Review of Spiral cycle 431 confirmed that the Document inventory guard is initialized to false and then computed after traversal. Existing tests checked the expression and its placement before matching, but did not reject an additional later reassignment that could make the serialized diagnostic diverge from the identity-binding decision.

## Narrow change

- Require exactly one initial `$documentInventoryTruncated = $false` assignment.
- Require exactly one computed truncation assignment using the reviewed global-incomplete OR discovered-greater-than-retained predicate.
- Require the computed assignment to follow initialization and precede Document matching and output serialization.
- Preserve the single serialized `document_inventory_truncated` field.

Test and documentation only. No production PowerShell changes, UIA access, UI interaction, message access, focus, typing, Enter, navigation, local runtime, Bridge, scheduler, Chrome/UIA session, SQLite or Ollama changes. `thread_identity_verified` and `send_authorized` remain false.

## Verification

Require all six exact-head Project 4 CI jobs: Windows junction/PowerShell coverage and Python 3.10–3.14 unit/CLI checks. Do not mark verified until all six pass on the final head.

## Preservation

No Project 2 changes, credentials, paid services or new dependencies. Draft/unmerged; stacked directly on Spiral cycle 431 (#893). No merge to `main`.
