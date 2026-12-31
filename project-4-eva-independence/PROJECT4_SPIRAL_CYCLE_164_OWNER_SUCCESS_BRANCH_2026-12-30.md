# Slobodna Eva — Spiral cycle 164: enforce the successful owner branch around ValuePattern acquisition

## Finding

Cycle 163 revalidates the retained UI Automation element immediately before ValuePattern acquisition. Its source-contract checks verified the owner properties and that the owner-failure marker appears before the value read, but did not prove that the acquisition and read are structurally nested inside the successful `else` branch.

## Isolated correction

- Add a focused structural source-contract regression for the complete owner gate.
- Require the failure branch to terminate after assigning `omnibox_owner_changed_before_route_read`.
- Require ValuePattern acquisition and the URI value read to occur only inside the successful owner branch.
- No production PowerShell behavior changes.

## Verification boundary

Run exact-head Project 4 CI across Python 3.10–3.14 and Windows PowerShell 5.1/PowerShell 7. Inspect the new regression's execution. This verifies source structure only; it does not prove live Lenovo UIA timing, conversation identity, end-to-end activation, or sending. The probe remains read-only and `send_authorized = $false`.

No stable Lenovo runtime, scheduler, Bridge, Chrome session, SQLite, Ollama, model, or installed files changed. No secrets, paid services, new dependencies, or financial activity.

Draft/unmerged; stacked on Spiral cycle 163, not main.
