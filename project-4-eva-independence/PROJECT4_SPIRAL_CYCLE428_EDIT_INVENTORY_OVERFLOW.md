# Slobodna Eva — Spiral cycle 428: distinguish Edit inventory capacity from overflow

## Trigger

Cycle 427 combines global UIA traversal incompleteness with the retained Edit-list cap. Static review found that reaching exactly 40 retained controls was treated as truncation even when the complete traversal observed exactly 40 controls and omitted none. Capacity and actual omission are separate facts.

## Narrow diagnostic correction

- Count every observed non-omnibox Edit control independently of the 40-control retained-list cap.
- Preserve the existing retained `edit_control_count` and `edit_inventory_at_capacity` fields.
- Add `edit_controls_discovered` as the observed count.
- Define `edit_inventory_truncated` as true only when the global traversal is incomplete or discovered Edit controls exceed the retained list.
- Preserve the 40-control retained cap, traversal budget, document inventory, ancestry matching and all identity/send safety flags.

Expected distinction: 40 discovered / 40 retained with a complete walk is at capacity but not truncated; 41 discovered / 40 retained is truncated. Any incomplete global UIA walk remains truncated regardless of counts.

## Verification

Add a source-contract regression for independent counting, cap placement, and the exact-capacity/overflow distinction. Exact-head CI must pass all six Project 4 jobs, including Python 3.10–3.14 and PowerShell syntax.

## Preservation

Read-only diagnostic output, regression and documentation only. No UI interaction, focus, typing, Enter, navigation, message access, local runtime, Bridge, scheduler, Chrome session, SQLite, Ollama or installed-file changes. No Project 2 changes, credentials, paid services or new dependencies. `thread_identity_verified` and `send_authorized` remain false. Draft/unmerged, stacked directly on Project 4 Spiral cycle 427 (#884). No merge to `main`.
