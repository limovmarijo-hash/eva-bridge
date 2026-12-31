# Slobodna Eva — Spiral cycle 238: validate Unicode in stored results

This cycle extends the UTF-8 integrity boundary from stored task requests to correlated Bridge results.

A schema-valid successful result can contain escaped lone high or low surrogate code units in nested string values or object keys. Although the raw JSON bytes are ASCII, decoding produces Python strings that cannot be represented as valid UTF-8. The relay must reject those results as \`invalid_result_json\` before returning payload content.

The regression covers both surrogate directions in values and keys, verifies the exact request-then-result read trace, and confirms that a valid escaped surrogate pair still decodes to a normal supplementary Unicode character.

The production change is confined to the iterative JSON validation pass: it checks every decoded string and object key for UTF-8 encodability while retaining the existing finite-number and nesting checks. It does not alter task dispatch or desktop permissions.

No Bridge dispatch, ActivationConsumer, local runtime, scheduler, Chrome/UIA interaction, focus, typing, Enter, navigation, message send, SQLite or Ollama changed. \`thread_identity_verified=false\`, \`send_authorized=false\`, \`message_sent=false\` and \`read_only=true\` remain unchanged.

Free-only; no secrets, paid services or new dependencies. Draft/unmerged; stacked on Spiral cycle 237, not \`main\`. Exact-head Python 3.10–3.14 and Windows CI are required before considering the fix verified.
