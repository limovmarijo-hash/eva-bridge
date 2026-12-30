# Slobodna Eva — Spiral cycle 159: preserve foreign-owner mismatch precedence

## Finding

Cycle 158 rejects a foreign-process omnibox before reading its ValuePattern. The safety property also depends on branch ordering: a mixed-owner UIA inventory must remain ambiguous even when one eligible foreground-process omnibox is present. A later refactor must not select that single local candidate and silently ignore the foreign element.

## Isolated increment

- Add a source-contract regression requiring the omnibox_owner_mismatch branch to run before the single-candidate branch.
- Pin the diagnostic-only, unverified thread and unauthorized-send output fields.
- No production PowerShell behavior changes.

## Safety boundary

Read-only test coverage only. No focus, click, typing, send, navigation, page/composer/response reads, raw URL output, or process launch. No stable Lenovo runtime, scheduler, Bridge, Chrome session, SQLite, Ollama, model, or installed files changed. No secrets, paid services, or new dependencies.

Exact-head Python 3.10–3.14 and Windows/PowerShell 5.1/7 CI are required. Static tests do not establish live Lenovo UIA ProcessId behavior or end-to-end activation. Thread identity remains unverified and sending remains unauthorized.

Draft/unmerged; stacked on Spiral cycle 158, not main.
