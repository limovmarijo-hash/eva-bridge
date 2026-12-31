# Slobodna Eva — Spiral cycle 160: pin foreign-owner mismatch assignment

## Finding

Cycle 158 introduced the foreground-process ownership gate for UIA omnibox candidates. Cycle 159 required a mixed-owner inventory to take the fail-closed mismatch branch before the single-local-candidate branch.

Review of the cycle-159 regression found one remaining source-contract gap: it checked the owner comparison and local-candidate append, and separately checked the mismatch classification and branch precedence, but did not pin the assignment that marks a foreign omnibox as an inventory mismatch.

## Isolated increment

- Add a focused regression requiring the owner gate to append an omnibox only when its UIA ProcessId equals the captured foreground owner PID.
- Require the complementary `else` branch to set `$omniboxOwnerMismatch = $true`.
- Keep the existing mismatch-precedence regression unchanged.
- Test-only; no production PowerShell behavior changes.

## Safety and verification boundary

The probe remains read-only. No focus, click, typing, send, navigation, page/composer/response reads, raw URL output, or process launch. Thread identity remains unverified and sending remains unauthorized.

Require exact-head Project 4 portable-core CI on Python 3.10–3.14 and Windows/PowerShell 5.1/7. Static source-contract coverage does not prove live Lenovo UIA ProcessId behavior or end-to-end activation.

No stable Lenovo runtime, scheduler, Bridge, Chrome session, SQLite, Ollama, model, or installed files changed. No secrets, paid services, or new dependencies.

Draft/unmerged; stacked on Spiral cycle 159, not main.
