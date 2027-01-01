# Slobodna Eva — Spiral cycle 161: revalidate before reading the omnibox value

## Finding

Cycle 160 pins the foreign-process mismatch assignment. Independent review of the read-only probe found a separate timing gap: the foreground HWND and process instance were revalidated after the UIA route candidate had already been read. If focus changed during or immediately after UIA enumeration, the probe would later clear the candidate, but it could still query the stale omnibox ValuePattern before detecting the change.

## Isolated correction

- Revalidate the foreground HWND, owner PID, process name, and process start time immediately before querying the single eligible omnibox ValuePattern.
- If the foreground identity is unavailable or differs, classify the probe as `foreground_window_changed_before_route_read` and do not read the omnibox value.
- Preserve the existing post-read identity check to catch a change during the read itself.
- Add a focused source-contract regression for the pre-read gate and its fail-closed branch.

## Safety and verification boundary

The probe remains read-only. No focus, click, typing, send, navigation, page/composer/response reads, raw URL output, or process launch. Thread identity remains unverified and sending remains unauthorized.

Require exact-head Project 4 portable-core CI on Python 3.10–3.14 and Windows/PowerShell 5.1/7. Static contract coverage does not prove live Lenovo UIA timing or end-to-end activation.

No stable Lenovo runtime, scheduler, Bridge, Chrome session, SQLite, Ollama, model, or installed files changed. No secrets, paid services, or new dependencies.

Draft/unmerged; stacked on Spiral cycle 160, not main.
