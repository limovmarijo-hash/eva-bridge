# Project 4 — Spiral cycle 41: compose saved-thread continuation and staging result proof

## Finding carried forward

Cycle 40 adds a Git-backed staging writer/reader. It deliberately stops at `queued` / `pending` / `completed` / `failed`. A generic Bridge success envelope alone is not sufficient evidence that the intended ChatGPT thread received the message.

## Isolated change

- Add `read_published_task` to recover the expected thread ID from the immutable `requests-v2` task itself.
- Add a coordinator that builds tasks only from the provenance-checked saved thread state, then publishes through the staging-only transport.
- Submission returns only `queued`; it never claims that a message was sent.
- Polling reads the exact immutable queued task, obtains its expected thread ID, then reads the correlated result from `results-v2`.
- Only after `validate_existing_thread_result` verifies the same thread, same foreground HWND, two input events, and Enter-after-text confirmation does the coordinator return `same_thread_send_confirmed`.
- Caller-supplied thread IDs and active browser URLs are not used to establish expected identity.

## Verification boundary

Injected-backend tests cover queue-only submission, pending state, exact same-thread/foreground confirmation, mismatched-thread rejection, terminal errors, and missing task state. Exact-head CI is pending.

This remains an isolated library composition. It does not wire into ActivationConsumer, invoke the private staging relay, execute a Bridge task, send UI input, or prove a real Chrome/ChatGPT round-trip. No stable queues, scheduler, ten-minute activation, local Windows configuration, SQLite/Ollama state, or `main` changes.

Draft only; no merge, local install, paid services, new dependencies, secrets, or financial activity.
