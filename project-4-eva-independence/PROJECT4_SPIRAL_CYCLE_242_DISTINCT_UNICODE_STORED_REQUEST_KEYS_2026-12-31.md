# Slobodna Eva — Spiral cycle 242: preserve distinct Unicode text values in stored requests

This test-only cycle complements cycle 241, which proves that NFC U+00E9 and NFD U+0065 U+0301 remain distinct in stored Bridge result-object keys.

The stored-request path is checked with a schema-valid `desktop_action/type_text` payload. Both Unicode normalization forms are carried as one text value, decoded without normalization, and preserved as distinct substrings. The status read must return the queued task and preserve the exact request-then-result read trace. This cycle tests string values, not JSON object keys.

No production decoder, Bridge dispatch, ActivationConsumer, local runtime, scheduler, Chrome/UIA interaction, focus, typing, Enter, navigation, message send, SQLite or Ollama changed. `thread_identity_verified=false`, `send_authorized=false`, `message_sent=false` and `read_only=true` remain unchanged.

Free-only; no secrets, paid services or new dependencies. Draft/unmerged; stacked on Spiral cycle 241, not `main`. Exact-head Python 3.10–3.14 and Windows CI required.
