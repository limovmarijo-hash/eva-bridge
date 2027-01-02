# Slobodna Eva — Spiral cycle 433: finalize Document truncation after the global walk

## Trigger

Cycle 432 verifies that the Document truncation predicate is assigned exactly once and before matching/serialization. A further ordering invariant should be explicit: the predicate must not be computed from a partial traversal state before the global walk and pending-stack finalization have completed.

## Narrow change

- Add a source-contract regression anchoring the end of the global traversal loop and its final pending-stack check.
- Require the unique Document truncation predicate to occur after that finalization and before Edit-to-Document matching and output serialization.
- Keep the predicate, production PowerShell, retention caps, UIA behavior, and identity/send safety flags unchanged.

Test and documentation only. No UIA access, UI interaction, message access, focus, typing, Enter, navigation, local runtime, Bridge, scheduler, Chrome/UIA session, SQLite or Ollama changes. `thread_identity_verified` and `send_authorized` remain false.

## Verification

Require all six exact-head Project 4 CI jobs: Windows junction/PowerShell coverage and Python 3.10–3.14 unit/CLI checks. Do not mark verified until all six pass on the final head.

## Preservation

No Project 2 changes, credentials, paid services or new dependencies. Draft/unmerged; stacked directly on Spiral cycle 432 (#894). No merge to `main`.
