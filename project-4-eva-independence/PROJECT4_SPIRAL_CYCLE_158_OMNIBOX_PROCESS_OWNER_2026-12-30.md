# Slobodna Eva — Spiral cycle 158: bind omnibox candidates to the foreground process

## Finding

Cycle 157 validates that the foreground HWND and its owning process instance remain stable across UIA inspection. A separate boundary remained implicit: the probe selected any UIA element whose AutomationId was `omnibox`, without checking the element's own UIA ProcessId against the foreground process PID. UIA provider trees can expose elements owned by another process, so the candidate should not be trusted solely because it appears beneath the inspected tree.

## Isolated increment

- Capture an explicit fail-closed mismatch flag for omnibox elements whose UIA ProcessId differs from the foreground HWND owner PID.
- Add only matching-process omnibox elements to the candidate list.
- If a foreign-process omnibox appears, classify the inventory as `omnibox_owner_mismatch` before reading a ValuePattern or emitting a route candidate.
- Add a source-contract regression proving the process-owner check precedes route-value access.

## Safety boundary

This is a narrow fail-closed hardening of the read-only probe. It does not focus windows, click, type, send, navigate, read page/composer/response content, emit raw URLs, or launch processes. It does not change the stable Lenovo runtime, scheduler, Bridge, Chrome session, SQLite, Ollama, model, or installed files. No secrets, paid services, or new dependencies.

Exact-head Python 3.10–3.14 and Windows/PowerShell 5.1/7 CI are required. The source-contract regression does not establish how the live Chrome UIA provider reports ProcessId on Marijo's Lenovo; the probe remains diagnostic-only. Thread identity remains unverified and sending remains unauthorized.

Draft/unmerged; stacked on Spiral cycle 157, not main.
