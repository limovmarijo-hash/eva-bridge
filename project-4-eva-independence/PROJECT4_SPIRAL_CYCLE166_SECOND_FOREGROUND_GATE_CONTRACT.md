# Slobodna Eva — Spiral cycle 166: pin complete second foreground identity gate

## Finding
Cycle 165 adds a second foreground-process revalidation after the retained omnibox owner check and immediately before ValuePattern acquisition. Its existing contract checks confirm several tokens and broad ordering, but do not pin the complete HWND/PID/process-name/process-start-time validation sequence as one gate.

## Isolated improvement
- Add a source-contract regression that extracts the second foreground gate up to ValuePattern acquisition.
- Assert the HWND, owner PID, process name, and process start-time checks occur in the required order.
- Assert exceptions reset the gate to fail-closed and the explicit failure classification remains present.
- No production PowerShell behavior changes.

## Verification boundary
This is static source-contract coverage only. It does not simulate UIA provider timing, prove an atomic foreground read, establish trusted conversation identity, or authorize sending. thread_identity_verified and send_authorized remain false.

No stable Lenovo runtime, scheduler, Bridge, Chrome session, SQLite, Ollama, model, or installed files changed. No secrets, paid services, new dependencies, or financial activity. Draft/unmerged; stacked on Spiral cycle 165, not main.
