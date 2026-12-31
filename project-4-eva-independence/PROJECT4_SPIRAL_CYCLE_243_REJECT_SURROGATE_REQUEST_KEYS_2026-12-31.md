# Slobodna Eva — Spiral cycle 243: reject unpaired surrogate keys in stored requests

Cycle 242 verifies that distinct NFC and NFD text values remain distinct in a stored request. This cycle closes a separate fail-closed boundary: escaped lone high- and low-surrogate code units used as JSON object keys in a stored request must be rejected by the strict UTF-8 protocol validator.

The regression begins with an otherwise valid schema-v2 task, adds one malformed escaped key at a time, and calls the read-only status path. Both payloads must raise `stored_task_invalid`; the read trace must contain only the exact `requests-v2` task path, proving that no corresponding `results-v2` path is read.

Test-only. No production decoder, Bridge dispatch, ActivationConsumer, local runtime, scheduler, Chrome/UIA interaction, focus, typing, Enter, navigation, message send, SQLite or Ollama changed. `thread_identity_verified=false`, `send_authorized=false`, `message_sent=false` and `read_only=true` remain unchanged.

Free-only; no secrets, paid services or new dependencies. Draft/unmerged; stacked on Spiral cycle 242, not `main`. Exact-head Python 3.10–3.14 and Windows CI required.
