# Slobodna Eva — Spiral cycle 426: expose Edit inventory capacity

## Trigger

The read-only existing-session UIA probe retains at most 40 Edit controls. A static review after cycle 425 found that the serialized result reports the observed count but does not state when that bounded inventory reaches its cap. In that case, downstream inspection cannot distinguish a comfortably small observed list from a list that may have omitted additional Edit controls.

## Narrow diagnostic correction

- Add `edit_inventory_at_capacity`, true when the observed Edit count reaches the existing 40-control bound.
- Keep the existing 40-control bound unchanged.
- Do not change enumeration, UIA access, ancestry matching, route classification, or any identity/send decision.
- Keep `thread_identity_verified` and `send_authorized` hard-coded false.

The new field means the inventory is at its observation limit; it does not claim that additional controls definitely exist, nor does it identify a composer.

## Verification

Add a source-contract regression requiring the existing cap and the serialized at-capacity flag to agree, with exactly one output field. Exact-head CI must pass all six Project 4 jobs, including PowerShell 7 and Windows PowerShell 5.1 parsing.

## Preservation

Read-only diagnostic output and regression test only. No UI interaction, focus, typing, Enter, navigation, message access, local runtime, Bridge, scheduler, Chrome session, SQLite, Ollama or installed-file changes. No Project 2 changes, credentials, paid services or new dependencies. Draft/unmerged, stacked directly on Spiral cycle 425 (#879). No merge to `main`.
