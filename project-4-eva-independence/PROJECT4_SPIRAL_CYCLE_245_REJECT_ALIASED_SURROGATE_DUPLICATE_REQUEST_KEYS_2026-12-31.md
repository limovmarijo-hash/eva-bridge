# Slobodna Eva — Spiral cycle 245: reject aliased surrogate duplicate request keys

Cycle 244 establishes that a valid escaped UTF-16 high/low pair is accepted as one Unicode scalar in a stored request object key. This complementary regression verifies that a literal Unicode key and its escaped surrogate-pair spelling are treated as the same decoded key and rejected as a duplicate. The stored request must be rejected before the results-v2 branch is read.

Test-only. No production decoder, Bridge dispatch, ActivationConsumer, local runtime, scheduler, Chrome/UIA interaction, focus, typing, Enter, navigation, message send, SQLite or Ollama changed. `thread_identity_verified=false`, `send_authorized=false`, `message_sent=false` and `read_only=true` remain unchanged.

Free-only; no secrets, paid services or new dependencies. Draft/unmerged; stacked on Spiral cycle 244, not main. Exact-head Python 3.10–3.14 and Windows CI required.
