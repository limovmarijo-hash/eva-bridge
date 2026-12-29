# Project 4 — Spiral cycle 55: replay after an OS-process restart

## Purpose

Cycle 54 recreated the continuation coordinator as a new Python object but retained the same test process. This cycle closes that evidence gap by replaying the same immutable task from a separately launched Python interpreter.

## Added regression

- Publish one synthetic existing-thread task to the temporary bare Git CLI relay.
- Preserve the original task bytes and persisted confirmed-thread state.
- Launch a child Python process with a fresh interpreter.
- Reconstruct `GitCliBackend`, `StagingRelayTaskTransport`, and `ThreadContinuationCoordinator` in that process using only the persisted state path and temporary Git remote.
- Replay the same task ID, text, and UTC timestamp.
- Require the same queued receipt and byte-for-byte identical relay task content after the child exits.
- Retain the existing conflicting-ID test, which must raise `RelayConflict` without altering the original bytes.

## Evidence boundary

This is a process-restart regression against a temporary bare Git repository and synthetic task/state only. It does not prove a separate machine restart, private staging relay, real Bridge dispatch, desktop/UI input, ActivationConsumer integration, scheduler operation, or a real ChatGPT round-trip.

No production Bridge code, stable runtime, scheduler, local Windows configuration, SQLite/Ollama state, or `main` changes. Draft only; no merge, secrets, paid services, new dependencies, or financial activity.
