# Slobodna Eva — Spiral cycle 235: invalid JSON string lexemes

This test-only cycle extends the stored-request JSON integrity boundary after cycles 228–234.

The regression feeds two malformed but otherwise schema-shaped stored requests through the actual status path:
- an invalid JSON string escape sequence inside the operation value;
- an unescaped raw control character inside that string value.

Both must fail as `stored_task_invalid` after exactly one read of the matching `requests-v2` path. Neither case may read the corresponding `results-v2` path or be mistaken for a queued/completed task.

No production decoder, relay, Bridge, ActivationConsumer, local runtime, scheduler, Chrome/UIA interaction, focus, typing, Enter, navigation, message send, SQLite or Ollama changed. `thread_identity_verified=false`, `send_authorized=false`, `message_sent=false` and `read_only=true` remain unchanged.

Free-only; no secrets, paid services or new dependencies. Draft/unmerged; stacked on Spiral cycle 234, not `main`. Exact-head Python 3.10–3.14 and Windows CI are required before considering the regression verified.
