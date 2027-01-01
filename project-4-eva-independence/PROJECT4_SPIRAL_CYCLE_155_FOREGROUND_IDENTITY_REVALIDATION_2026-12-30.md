# Slobodna Eva — Spiral cycle 155: revalidate foreground identity after UIA inspection

## Finding

The read-only probe captured the foreground HWND and owning PID before walking the UIA tree, but did not verify that the same window and process still owned the foreground when inspection finished. A slow or changing UIA provider could therefore produce a route candidate for a window that was no longer active.

## Isolated correction

- Capture the foreground process start time as additional process-instance provenance.
- After bounded UIA enumeration, re-read the foreground HWND and its owning PID.
- Re-open the process by PID and require matching process name and start time.
- If any check fails or provenance is unavailable, clear the conversation host and thread candidate and classify the observation as `foreground_window_changed_during_probe`.
- Emit explicit foreground identity stability booleans and extend the source-contract regression.

## Safety and scope

The probe remains read-only. No focus, click, typing, send, navigation, window/tab change, page/composer/response content read, raw URL output, or process launch is added. No stable Lenovo runtime, scheduler, Bridge, Chrome session, SQLite, Ollama, model, or installed files are changed. No secrets, paid services, or new dependencies.

This cycle strengthens portable probe logic only. GitHub CI cannot prove live Lenovo foreground identity; that still requires executing the read-only probe on the actual Lenovo through its local Bridge. Thread identity remains unverified and sending remains unauthorized.
