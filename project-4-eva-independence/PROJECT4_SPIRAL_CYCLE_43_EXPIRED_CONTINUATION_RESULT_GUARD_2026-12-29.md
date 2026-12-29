# Project 4 — Spiral cycle 43: reject expired continuation results

## Finding carried forward

Cycle 42 composed the saved-thread task builder, coordinator, and real Git CLI transport in a temporary bare repository. A code review found that the immutable task carried a five-minute expiry, but polling did not compare the current time or a successful Bridge result's `completed_at` against that deadline. A delayed or stale success could therefore be accepted after the task's authorization window.

## Isolated correction

- The coordinator validates that its polling clock is UTC.
- At or after the task's exclusive expiry instant, polling returns terminal `failed / task_expired`, including when no Bridge result exists.
- The transport compares a successful result's `completed_at` against the immutable task expiry supplied by the coordinator. A result completed at or after expiry is rejected as `task_expired`, even if it is observed before the poller's clock reaches expiry.
- Existing task immutability, task/thread correlation, strict same-thread/HWND/input-event confirmation, and staging branch allowlist remain unchanged.

## Regression coverage

- Exact-deadline poll of a task with no result returns `task_expired`.
- A synthetic success timestamped after task expiry is rejected even when polled before expiry.
- Existing pending, successful confirmation, wrong-thread, terminal-error, and real temporary Git relay tests remain in the suite.

## Verification boundary

This is an isolated portable-core correction. It does not access the private staging relay, invoke EVA Local Bridge, send UI input, integrate with ActivationConsumer, or prove a real Chrome/ChatGPT round-trip. No stable runtime, scheduler, ten-minute activation, local Windows configuration, SQLite/Ollama state, or `main` changes.

Draft only; no merge, secrets, paid services, new dependencies, or financial activity.
