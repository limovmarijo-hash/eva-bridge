# Slobodna Eva — Spiral cycle 162: structurally enforce the pre-read identity gate

## Finding

Cycle 161 adds a fail-closed foreground identity revalidation before reading the UI Automation omnibox ValuePattern. Its initial source-contract test checks that the guard and failure classification appear before the read, but that ordering assertion alone does not prove the read remains structurally nested inside the successful `else` branch.

## Isolated correction

- Add a regression requiring the complete pre-read conditional shape.
- Require the ValuePattern acquisition and value read to remain inside the successful identity branch.
- Require the changed-foreground classification to remain in the failure branch.
- Keep production PowerShell unchanged.

## Verification boundary

Require exact-head Project 4 CI on Python 3.10–3.14 and Windows/PowerShell 5.1/7. Inspect logs to confirm the new test executes. This remains a source-contract regression; it does not prove live Lenovo UIA timing or end-to-end activation.

No stable Lenovo runtime, scheduler, Bridge, Chrome session, SQLite, Ollama, model, or installed files changed. No secrets, paid services, new dependencies, or financial activity.

Draft/unmerged; stacked on Spiral cycle 161, not main.
