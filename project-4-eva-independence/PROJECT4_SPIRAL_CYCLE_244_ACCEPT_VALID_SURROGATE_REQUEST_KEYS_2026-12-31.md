# Slobodna Eva — Spiral cycle 244: accept valid surrogate pairs in stored request keys

Cycle 243 rejects escaped lone high- and low-surrogate code units in stored request object keys. This complementary test confirms that a valid escaped UTF-16 high/low pair decodes to its single Unicode scalar value when used as a JSON object key. It tests the strict decoder directly, independently of schema-level rejection of unknown request fields.

Test-only. No production decoder, Bridge dispatch, ActivationConsumer, local runtime, scheduler, Chrome/UIA interaction, focus, typing, Enter, navigation, message send, SQLite or Ollama changed. `thread_identity_verified=false`, `send_authorized=false`, `message_sent=false` and `read_only=true` remain unchanged.

Free-only; no secrets, paid services or new dependencies. Draft/unmerged; stacked on Spiral cycle 243, not main. Exact-head Python 3.10–3.14 and Windows CI required.
