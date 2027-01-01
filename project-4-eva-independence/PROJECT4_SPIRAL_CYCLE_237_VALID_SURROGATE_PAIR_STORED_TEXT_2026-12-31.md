# Slobodna Eva — Spiral cycle 237: accept valid paired surrogate text

This test-only cycle complements cycle 236's rejection of unpaired UTF-16 surrogate code units.

A schema-valid `desktop_action` / `type_text` stored request contains the valid JSON escape pair `\\ud83d\\ude00`. JSON decoding must produce a valid Unicode scalar value, and the relay must accept the request, returning the normal queued status. The read trace must contain the matching `requests-v2` path followed by its correlated `results-v2` path.

This distinguishes a valid supplementary Unicode character from the lone high/low surrogate cases rejected in cycle 236. It exercises only stored request validation and status reading; it does not dispatch typing or any desktop action.

No production decoder, relay, Bridge, ActivationConsumer, local runtime, scheduler, Chrome/UIA interaction, focus, typing, Enter, navigation, message send, SQLite or Ollama changed. `thread_identity_verified=false`, `send_authorized=false`, `message_sent=false` and `read_only=true` remain unchanged.

Free-only; no secrets, paid services or new dependencies. Draft/unmerged; stacked on Spiral cycle 236, not `main`. Exact-head Python 3.10–3.14 and Windows CI are required before considering the regression verified.
