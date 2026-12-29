# Project 4 — Spiral cycle 42: real Git transport coordinator integration

## Finding carried forward

Cycle 40 independently tested the Git plumbing backend. Cycle 41 tested the coordinator with an injected in-memory backend. Those two layers were green separately, but their composition had not yet been exercised in one end-to-end test.

## Isolated change

- Compose the existing saved-thread state builder, staging-only coordinator, and real `GitCliBackend`.
- Use a temporary bare Git repository with only `requests-v2` and `results-v2` branches.
- Verify that submission publishes an immutable task and the coordinator recovers its expected thread ID from the published task.
- Simulate only the Bridge result publisher by writing a correlated synthetic result to the temporary `results-v2` branch; no desktop action or real ChatGPT send is performed.
- Verify the coordinator accepts only the same-thread/HWND/Enter evidence already required by the result validator.
- Assert the caller's current branch, HEAD, and working tree remain unchanged, and the remote contains only the two allowed staging branches.

## Verification boundary

This is a local temporary-repository integration test in CI. It does not access the private staging relay, invoke EVA Local Bridge, send UI input, integrate with ActivationConsumer, change the stable ten-minute activation, or prove a real Chrome/ChatGPT round-trip.

No production runtime, local Windows configuration, scheduler, SQLite/Ollama state, or `main` changes. Draft only; no merge, secrets, paid services, new dependencies, or financial activity.
