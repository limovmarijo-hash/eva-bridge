# Slobodna Eva — Spiral cycle 437: bind Current-property extraction to the fail-closed walk boundary

## Trigger

Cycle 436 binds each TreeWalker operation to its own provider-error catch. The global walk's Current-property access is also the source snapshot used for control type, AutomationId, Edit/Document discovery, and omnibox candidate collection. A regression should ensure those dependent reads and candidate additions cannot drift outside that same guarded region.

## Narrow correction

- Add a source-contract regression requiring Current, ControlType, AutomationId, and Edit/Document/omnibox candidate extraction to remain inside the global walk's same try block.
- Require that block's catch to set the global enumeration-truncated flag.
- Require the truncated route classification to precede the remaining omnibox route branches.
- Keep this source-only; do not execute UIA or interact with the desktop.

## Verification

Run the complete six-job exact-head Project 4 workflow: Windows junction/PowerShell coverage and Python 3.10–3.14 unit/CLI checks. Do not mark the cycle verified until all six pass on the final head.

## Preservation

Test and documentation only. No production PowerShell changes, UIA access, UI interaction, message access, focus, typing, Enter, navigation, local runtime, Bridge, scheduler, Chrome/UIA session, SQLite or Ollama changes. `thread_identity_verified` and `send_authorized` remain false. No Project 2 changes, credentials, paid services or new dependencies. Draft/unmerged. No merge to `main`.
