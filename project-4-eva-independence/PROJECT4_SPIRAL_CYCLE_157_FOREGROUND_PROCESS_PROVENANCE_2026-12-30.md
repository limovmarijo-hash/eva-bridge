# Slobodna Eva — Spiral cycle 157: pin complete foreground process provenance

## Finding

Cycle 156 locks the fail-closed output when foreground identity changes during UIA inspection. A neighboring safety invariant was implemented in the probe but not independently pinned by a dedicated source-contract regression: a candidate may survive only if the final foreground HWND, owning PID, process name, and process start time all match the initial observation.

The probe also initializes the identity result to false and only attempts final validation when the initial process start time was successfully read. If that provenance is unavailable, the route candidate must remain cleared.

## Isolated increment

- Add a test requiring the final HWND to equal the initial HWND.
- Require the final HWND's owning PID to equal the initial PID.
- Require process name and UTC process start time to match, guarding against PID reuse.
- Add a fail-closed contract test for missing initial process start-time provenance.
- Require the route host and thread candidate to be cleared and send authorization to remain false.

Production PowerShell behavior is unchanged; this is a test-only Spiral increment.

## Safety boundary

The probe remains read-only. This cycle does not interact with focus, clicks, typing, sending, navigation, page/composer/response content, raw URLs, or process launch. It does not change the stable Lenovo runtime, scheduler, Bridge, Chrome session, SQLite, Ollama, model, or installed files. No secrets, paid services, or new dependencies.

Exact-head Python 3.10–3.14 and Windows/PowerShell 5.1/7 CI are required. Static source-contract tests do not prove live Lenovo foreground identity or end-to-end activation. Thread identity remains unverified and sending remains unauthorized.

Draft/unmerged; stacked on Spiral cycle 156, not main.
