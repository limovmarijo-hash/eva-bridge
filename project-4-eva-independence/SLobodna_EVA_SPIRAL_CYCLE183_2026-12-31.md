# Slobodna Eva — Spiral cycle 183: pin fail-closed route-read gates

## Finding
Cycle 182 proves that both retained-omnibox identity predicates conjunctively bind the owner PID, exact AutomationId, and Edit control type. That source-contract test does not by itself prove that failed identity/foreground checks actually block the two sensitive operations: acquiring ValuePattern and reading its URI value.

## Isolated test-only increment
- Pin the pre-read retained-element failure branch before ValuePattern acquisition.
- Pin the pre-acquisition foreground failure branch as the only route into ValuePattern acquisition.
- Pin the post-acquisition owner and foreground failure branches before the URI value read.
- Preserve the read-only probe; no production PowerShell behavior changes.

## Verification boundary
This is static source-contract coverage only. It does not prove live Lenovo UI Automation timing, trusted conversation identity, or end-to-end activation. The probe remains read-only; `thread_identity_verified = $false` and `send_authorized = $false`.

No stable Lenovo runtime, Bridge, scheduler, Chrome session, SQLite, Ollama, model, or installed files changed. No secrets, paid services, new dependencies, or financial activity. Draft/unmerged; stacked on Spiral cycle 182, not `main`. Exact-head Python 3.10–3.14 and Windows PowerShell CI required.
