# Slobodna Eva — Spiral cycle 249: preserve distinct canonical Unicode object keys

Complementary acceptance regression after cycles 244–248. JSON object-key equality is based on the decoded Unicode scalar sequence, not canonical Unicode normalization. A composed NFC key (U+00E9) and its decomposed NFD spelling (U+0065 U+0301) are distinct JSON keys and must both survive strict decoding and stored-task validation. The test verifies both values remain independently accessible and the valid request proceeds to the queued result lookup.

Test-only. No production decoder, Bridge dispatch, ActivationConsumer, local runtime, scheduler, Chrome/UIA interaction, focus, typing, Enter, navigation, message send, SQLite or Ollama changed. No task is submitted to the live Bridge. The test uses in-memory staging branches only. `thread_identity_verified=false`, `send_authorized=false`, `message_sent=false` and `read_only=true` remain unchanged.

Free-only; no secrets, paid services or new dependencies. Draft/unmerged; stacked on Spiral cycle 248, not `main`. Exact-head Python 3.10–3.14 and Windows CI required.
