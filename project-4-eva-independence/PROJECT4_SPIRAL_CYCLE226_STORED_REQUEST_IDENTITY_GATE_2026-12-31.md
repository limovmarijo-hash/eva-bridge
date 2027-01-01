# Slobodna Eva — Spiral cycle 226: stored request identity gate

## Finding

Cycle 225 proves invalid task IDs, missing request records, and malformed stored requests cannot trigger a result-branch read. The remaining explicit validation branch is a structurally valid request whose embedded task ID does not match the requested path/task ID.

## Isolated regression

A new test stores a valid schema-v2 task under the requested task path while its embedded task ID differs. It requires `stored_task_mismatch` and asserts the exact read trace contains only the request branch/path—never the result branch.

## Verification boundary

Test-only. No production relay code, ActivationConsumer wiring, local Bridge task, UIA/Chrome interaction, focus, typing, Enter, navigation, message send, stable Lenovo/Windows runtime, scheduler, Chrome session, SQLite, Ollama or installed file changed. `thread_identity_verified = false`, `send_authorized = false`, `message_sent = false`, and `read_only = true` remain unchanged. No local execution or delivery is claimed. Free-only; no secrets, paid services or new dependencies. Draft/unmerged; stacked on Spiral cycle 225, not main. Exact-head Python 3.10–3.14 and Windows CI required.