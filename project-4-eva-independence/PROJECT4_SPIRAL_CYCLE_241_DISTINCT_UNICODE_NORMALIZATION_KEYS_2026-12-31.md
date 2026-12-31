# Slobodna Eva — Spiral cycle 241: preserve distinct Unicode normalization forms

This test-only cycle complements cycle 240's rejection of duplicate JSON keys that become identical after JSON decoding.

JSON object keys are compared as decoded strings; the relay must not silently apply Unicode normalization. The precomposed key U+00E9 (NFC) and the decomposed sequence U+0065 U+0301 (NFD) are distinct strings and must both survive as separate result keys.

The regression stores both spellings in one nested Bridge result and asserts successful correlated result retrieval, the exact values under both distinct keys, and the exact request-then-result read trace.

No production decoder, Bridge dispatch, ActivationConsumer, local runtime, scheduler, Chrome/UIA interaction, focus, typing, Enter, navigation, message send, SQLite or Ollama changed. `thread_identity_verified=false`, `send_authorized=false`, `message_sent=false` and `read_only=true` remain unchanged.

Free-only; no secrets, paid services or new dependencies. Draft/unmerged; stacked on Spiral cycle 240, not `main`. Exact-head Python 3.10–3.14 and Windows CI required.
