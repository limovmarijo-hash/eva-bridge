# Project 4 — Spiralni sustav napretka Eve, ciklus 42
## Duboko ugniježđeni JSON: fail-closed normalizacija

### Finding
Cycle 41 made duplicate JSON keys fail closed. An additional parser boundary remained: Python's JSON decoder can raise `RecursionError` on deeply nested untrusted JSON before schema validation. That exception was not normalized by the relay's protocol boundary and could escape a result poll.

### Isolated change
- Catch `RecursionError` alongside JSON syntax/type failures in `_decode_object`.
- Convert it to the caller-provided `RelayProtocolError` code.
- Add a regression with 1,500 nested arrays and a control test for ordinary JSON plus duplicate-key rejection.
- Preserve the existing duplicate-key object-pairs hook and all status/schema semantics.

### Boundaries
- Staging-only relay module and isolated tests.
- No ActivationConsumer wiring, Bridge task dispatch, local install, Chrome/UIA, Task Scheduler, stable ten-minute activation, SQLite or Ollama change.
- No `main` change; Draft stacked on PR #98.
- No paid service, secrets, or financial activity.

### Verification status
- Regression source added; hosted CI must verify the exact resulting head.
- This change does not establish local Bridge dispatch or real ChatGPT activation.
- Keep Draft; do not merge to `main`.
