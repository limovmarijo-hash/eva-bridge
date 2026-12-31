# Slobodna Eva — Spiral cycle 165: revalidate foreground immediately before ValuePattern acquisition

## Finding
Cycle 164 proves that ValuePattern acquisition and the route-value read are structurally inside the successful retained-omnibox owner branch. A remaining timing gap exists because reading the retained UIA element's owner and AutomationId can itself take time after the preceding foreground-process check.

## Isolated correction
- Revalidate foreground HWND, owner PID, process name, and process start time again after the retained omnibox owner check.
- Acquire/read ValuePattern only inside the successful second foreground-identity branch.
- Fail closed with `foreground_window_changed_before_value_pattern` if any identity field is unavailable or changed.
- Add source-contract regressions for ordering and failure-branch isolation.
- Run the existing static probe contract suite on Windows as well as Python 3.10–3.14; preserve PowerShell 5.1/7 parsing.

## Verification boundary
This narrows a UIA timing window but does not make the UIA provider read atomic, establish trusted conversation identity, prove live Lenovo timing, or authorize sending. The probe remains read-only and `send_authorized = $false`.

No stable Lenovo runtime, scheduler, Bridge, Chrome session, SQLite, Ollama, model, or installed files changed. No secrets, paid services, new dependencies, or financial activity. Draft/unmerged; stacked on Spiral cycle 164, not main.
