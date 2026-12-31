# Slobodna Eva — Spiral cycle 236: unpaired surrogate in stored text

This test-only cycle extends the stored-request JSON integrity boundary after cycle 235.

The regression stores schema-valid `desktop_action` / `type_text` requests whose text contains an escaped lone high or low UTF-16 surrogate (`\\ud800` / `\\udfff`). JSON decoding can materialize these as Python strings, but they cannot be encoded as valid UTF-8. The relay must reject each as `stored_task_invalid` before reading the matching `results-v2` path.

The test asserts the exact read trace contains only the matching `requests-v2` path for both malformed values.

No production decoder, relay, Bridge, ActivationConsumer, local runtime, scheduler, Chrome/UIA interaction, focus, typing, Enter, navigation, message send, SQLite or Ollama changed. `thread_identity_verified=false`, `send_authorized=false`, `message_sent=false` and `read_only=true` remain unchanged.

Free-only; no secrets, paid services or new dependencies. Draft/unmerged; stacked on Spiral cycle 235, not `main`. Exact-head Python 3.10–3.14 and Windows CI are required before considering the regression verified.
