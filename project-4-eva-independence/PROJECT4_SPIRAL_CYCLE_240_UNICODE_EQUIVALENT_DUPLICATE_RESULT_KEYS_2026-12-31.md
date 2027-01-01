# Slobodna Eva — Spiral cycle 240: reject duplicate Unicode-equivalent JSON keys

This test-only cycle closes an aliasing boundary in stored Bridge results.

A JSON object may spell the same Unicode key literally and as an escaped UTF-16 surrogate pair. After JSON decoding, both spellings represent the same Python string. The strict duplicate-key hook must reject the duplicate rather than silently accepting a last-value-wins payload.

The regression inserts both spellings of the same supplementary character as sibling keys in a correlated stored result. It asserts `invalid_result_json` and the exact request-then-result read trace. It does not change production code or dispatch behavior.

No Bridge dispatch, ActivationConsumer, local runtime, scheduler, Chrome/UIA interaction, focus, typing, Enter, navigation, message send, SQLite or Ollama changed. `thread_identity_verified=false`, `send_authorized=false`, `message_sent=false` and `read_only=true` remain unchanged.

Free-only; no secrets, paid services or new dependencies. Draft/unmerged; stacked on Spiral cycle 239, not `main`. Exact-head Python 3.10–3.14 and Windows CI required.
