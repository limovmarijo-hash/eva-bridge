# Project 4 — Spiral cycle 45: validate the Git-relayed task with the real Bridge

## Finding carried forward

Cycle 42 proved coordinator composition over a temporary bare Git relay, using a synthetic result publisher. Cycle 44 proved that a task built from provenance-checked saved thread state is accepted by the production eva_local_bridge.validate_task validator. Those checks were separate: the exact serialized bytes read back from the Git transport had not yet been passed through the production Bridge validator in the same integration test.

## Isolated regression

- Extend the existing temporary-bare-repository coordinator integration test.
- Read the exact immutable task bytes back from requests-v2 after publication.
- Validate those bytes with the production eva_local_bridge.validate_task function.
- Freeze only the validator clock to the deterministic task creation time, isolating the schema contract from wall-clock expiry.
- Assert the validator's accepted task is identical to the task recovered through the transport.
- Keep the existing synthetic result-publisher test and same-thread/HWND/Enter confirmation gate unchanged.

## Verification boundary

This remains a portable integration test. It does not access the private staging relay, dispatch a Bridge task, perform UI input, integrate the coordinator into ActivationConsumer, change the stable ten-minute activation, or prove a real Chrome/ChatGPT round-trip. No local Windows configuration, scheduler, SQLite/Ollama state, or main changes.

Draft only; exact-head CI is required. No merge, secrets, paid services, new dependencies, or financial activity.
