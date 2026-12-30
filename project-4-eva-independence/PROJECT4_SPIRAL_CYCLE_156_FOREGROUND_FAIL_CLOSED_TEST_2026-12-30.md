# Slobodna Eva — Spiral cycle 156: assert complete foreground-mismatch fail-closed output

## Finding

Cycle 155 clears both the conversation host and thread candidate when the foreground HWND/process identity changes during UIA inspection. Its source-contract regression asserted that the thread candidate is cleared, but did not explicitly lock the host-clearing invariant or verify that both cleared values are the ones serialized after the failure branch.

## Isolated increment

- Add a focused regression for the complete foreground-mismatch branch.
- Require the mismatch classification, null conversation host, and null thread candidate to occur before output serialization.
- Require the output object to serialize the cleared host and candidate variables.
- Keep production PowerShell behavior unchanged; this is a test-only Spiral increment.

## Safety and scope

No focus, click, typing, send, navigation, window/tab change, page/composer/response content read, raw URL output, or process launch. No stable Lenovo runtime, scheduler, Bridge, Chrome session, SQLite, Ollama, model, or installed files changed. No secrets, paid services, or new dependencies.

Exact-head Python 3.10–3.14 and Windows/PowerShell 5.1/7 CI required. Static source-contract tests do not prove live Lenovo foreground identity or end-to-end activation. Thread identity remains unverified and sending remains unauthorized.

Draft/unmerged; stacked on Spiral cycle 155, not main.
