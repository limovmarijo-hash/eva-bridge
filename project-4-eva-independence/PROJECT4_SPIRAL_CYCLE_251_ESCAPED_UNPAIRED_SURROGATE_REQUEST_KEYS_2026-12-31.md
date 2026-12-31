# Slobodna Eva — Spiral cycle 251: reject escaped unpaired surrogate request keys

Complementary fail-closed regression after cycle 250. Stored request JSON containing an escaped lone high-surrogate or low-surrogate code unit in an object key must be rejected as `stored_task_invalid`. The test confirms that the strict decoder rejects both decoded invalid Unicode keys before any `results-v2` read.

This closes the escaped-key counterpart to cycle 250's literal-code-unit coverage. It does not change production code or task validation.

Test-only. No production decoder, Bridge dispatch, ActivationConsumer, local runtime, scheduler, Chrome/UIA interaction, focus, typing, Enter, navigation, message send, SQLite or Ollama changed. The test uses in-memory staging branches only. `thread_identity_verified=false`, `send_authorized=false`, `message_sent=false` and `read_only=true` remain unchanged.

Free-only; no secrets, paid services or new dependencies. Draft/unmerged; stacked on Spiral cycle 250, not `main`. Exact-head Python 3.10–3.14 and Windows CI required.
