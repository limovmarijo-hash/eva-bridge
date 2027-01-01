# Slobodna Eva — Spiral cycle 163: revalidate omnibox element ownership before route read

## Finding

Cycle 162 structurally enforces a foreground HWND/process-instance check before reading the UIA omnibox ValuePattern. The retained UIA element was originally checked for foreground-process ownership during inventory, but that element's current provider identity was not rechecked immediately before ValuePattern acquisition.

## Isolated correction

- Re-read the retained element's current UIA properties immediately before ValuePattern acquisition.
- Require its current ProcessId to equal the captured foreground owner PID.
- Require its current AutomationId to remain exactly `omnibox`.
- Fail closed with `omnibox_owner_changed_before_route_read` if either property is unavailable or mismatched.
- Add a focused source-contract regression.
- Preserve the existing pre-read foreground identity gate and post-probe foreground identity revalidation.

## Verification boundary

Require exact-head Project 4 CI on Python 3.10–3.14 and Windows/PowerShell 5.1/7. Inspect the new regression's execution. This narrows a UIA provider-staleness window but cannot make UI Automation reads atomic; the post-probe identity gate remains necessary. It does not prove live Lenovo UIA timing, conversation identity, automatic activation, or sending.

No stable Lenovo runtime, scheduler, Bridge, Chrome session, SQLite, Ollama, model, or installed files changed. No secrets, paid services, new dependencies, or financial activity.

Draft/unmerged; stacked on Spiral cycle 162, not main.
