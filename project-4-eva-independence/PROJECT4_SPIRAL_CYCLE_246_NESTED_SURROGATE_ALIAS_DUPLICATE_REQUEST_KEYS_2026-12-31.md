# Slobodna Eva — Spiral cycle 246: reject nested aliased surrogate duplicate request keys

Cycle 245 covers a literal Unicode scalar key and its escaped UTF-16 surrogate-pair spelling at the stored-request root. This complementary regression places the alias pair inside a nested object in the stored request. Recursive JSON object-pair validation must reject the duplicate as `stored_task_invalid` before any `results-v2` read.

Test-only. No production decoder, Bridge dispatch, ActivationConsumer, local runtime, scheduler, Chrome/UIA interaction, focus, typing, Enter, navigation, message send, SQLite or Ollama changed. `thread_identity_verified=false`, `send_authorized=false`, `message_sent=false` and `read_only=true` remain unchanged.

Free-only; no secrets, paid services or new dependencies. Draft/unmerged; stacked on Spiral cycle 245, not main. Exact-head Python 3.10–3.14 and Windows CI required.
