# Slobodna Eva — Spiral cycle 247: reject nested Unicode key aliases inside arrays

Cycle 246 covers aliased duplicate object keys nested inside another object. This complementary regression places the nested object inside an array in a stored request. Recursive duplicate-key validation must reject the request as `stored_task_invalid` before any `results-v2` read.

Test-only. No production decoder, Bridge dispatch, ActivationConsumer, local runtime, scheduler, Chrome/UIA interaction, focus, typing, Enter, navigation, message send, SQLite or Ollama changed. `thread_identity_verified=false`, `send_authorized=false`, `message_sent=false` and `read_only=true` remain unchanged.

Free-only; no secrets, paid services or new dependencies. Draft/unmerged; stacked on Spiral cycle 246, not `main`. Exact-head Python 3.10–3.14 and Windows CI required.
