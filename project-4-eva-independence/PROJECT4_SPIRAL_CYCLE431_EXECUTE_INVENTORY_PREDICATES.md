# Slobodna Eva — Spiral cycle 431: execute inventory truncation predicates

## Trigger

Static review of cycle 430 found that the new Document inventory contract test contained hard-coded expressions such as `False or 20 > 20`. The assertions did not evaluate the production PowerShell predicate. The adjacent Edit inventory test had the same weakness.

## Narrow change

- Extract the actual Edit and Document inventory-truncation assignment expressions from the PowerShell source/output.
- Accept only the reviewed expression grammar: global enumeration incomplete OR discovered count greater than retained count.
- Evaluate the exact-capacity, overflow, and incomplete-walk truth-table cases against the extracted expression.
- Avoid `eval`, PowerShell execution, UIA access, and any production probe changes.

This is a test-quality correction only. No UI interaction, message access, focus, typing, Enter, navigation, local runtime, Bridge, scheduler, Chrome/UIA session, SQLite or Ollama changes. `thread_identity_verified` and `send_authorized` remain false.

## Verification

Run the exact-head Project 4 workflow and require all six jobs: Windows junction/PowerShell coverage and Python 3.10–3.14 unit/CLI checks. Do not mark the cycle verified until all six jobs pass on the final head.

## Preservation

No Project 2 changes, credentials, paid services or new dependencies. Draft/unmerged; stacked directly on Spiral cycle 430 (#890). No merge to `main`.
