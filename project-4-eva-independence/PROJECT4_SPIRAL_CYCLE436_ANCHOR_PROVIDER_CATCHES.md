# Slobodna Eva — Spiral cycle 436: anchor provider failures to their exact catch blocks

## Trigger

Spiral cycle 435 independently checked that the Current-property read, first-child lookup, and next-sibling lookup each lead to fail-closed truncation. Review of the new regression found that its non-greedy regular expressions could still span intervening source and match a later catch block. The test should bind each operation to the catch block at the same PowerShell indentation level.

## Narrow correction

- Extract only same-indentation `try/catch` pairs for each of the three global TreeWalker operations.
- Require the Current-property read's own catch to set `$enumerationTruncated = $true`.
- Require first-child and next-sibling lookup catches to set the truncation flag and clear `$child`.
- Keep the check source-only; do not execute UIA or interact with the desktop.

## Verification

Run the complete six-job exact-head Project 4 workflow: Windows junction/PowerShell coverage and Python 3.10–3.14 unit/CLI checks. The regression must fail if an operation is left without its own same-level fail-closed catch, even if a later catch contains the expected assignments.

## Preservation

Test and documentation only. No production PowerShell changes, UIA access, UI interaction, message access, focus, typing, Enter, navigation, local runtime, Bridge, scheduler, Chrome/UIA session, SQLite or Ollama changes. `thread_identity_verified` and `send_authorized` remain false. No Project 2 changes, credentials, paid services or new dependencies. Draft/unmerged. No merge to `main`.
