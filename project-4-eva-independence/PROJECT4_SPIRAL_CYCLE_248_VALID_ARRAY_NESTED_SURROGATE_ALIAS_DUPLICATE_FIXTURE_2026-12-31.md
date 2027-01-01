# Slobodna Eva — Spiral cycle 248: make the array-nested Unicode duplicate fixture valid JSON

Corrective follow-up to cycle 247. The prior raw Python string escaped JSON quote delimiters, so the fixture could be rejected as malformed JSON without reaching recursive duplicate-key validation. This cycle uses ordinary JSON quote delimiters and retains only the escaped UTF-16 surrogate-pair spelling. A standard JSON parse is asserted to succeed before the relay is tested; the relay must then reject the duplicate as `stored_task_invalid` before any `results-v2` read.

Test-only. No production decoder, Bridge dispatch, ActivationConsumer, local runtime, scheduler, Chrome/UIA interaction, focus, typing, Enter, navigation, message send, SQLite or Ollama changed. `thread_identity_verified=false`, `send_authorized=false`, `message_sent=false` and `read_only=true` remain unchanged.

Free-only; no secrets, paid services or new dependencies. Draft/unmerged; stacked on Spiral cycle 247, not `main`. Exact-head Python 3.10–3.14 and Windows CI required.