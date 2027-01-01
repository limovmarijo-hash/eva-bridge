# Slobodna Eva — Spiral cycle 168: revalidate after ValuePattern acquisition

## Finding
Cycle 167 closes the Boolean-conjunction gap in the second foreground identity predicate. A further timing boundary remains: UI Automation's GetCurrentPattern call can itself take time after the preceding foreground and retained-omnibox owner checks. The code then reads ValuePattern.Current.Value without rechecking those identities after acquisition.

## Isolated correction
- After ValuePattern acquisition, re-read the retained element's current owner PID and AutomationId.
- Revalidate the foreground HWND, owner PID, process name, and process start time after acquisition.
- Read ValuePattern.Current.Value only if both post-acquisition checks succeed.
- Fail closed with distinct owner-change and foreground-change classifications.
- Add a static source-contract regression pinning the required ordering and failure branches.
- Keep the probe read-only; no focus, click, typing, send, navigation, or page/composer content reads.

## Verification boundary
This narrows the post-acquisition timing window but does not make UIA provider operations atomic, establish trusted conversation identity, prove live Lenovo timing, or authorize sending. thread_identity_verified and send_authorized remain false. Exact-head Python 3.10–3.14 and Windows/PowerShell 5.1/7 CI are required before considering the cycle verified.

No stable Lenovo runtime, scheduler, Bridge, Chrome session, SQLite, Ollama, model, or installed files changed. No secrets, paid services, new dependencies, or financial activity.

Draft/unmerged; stacked on Spiral cycle 167, not main.
