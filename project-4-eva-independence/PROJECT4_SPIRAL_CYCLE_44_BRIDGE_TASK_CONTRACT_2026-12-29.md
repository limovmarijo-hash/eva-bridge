# Project 4 — Spiral cycle 44: cross-check continuation task against Bridge validator

## Finding carried forward

Cycles 38–43 separately built the saved-thread task adapter, validated the UIA result gate, added staging-only Git transport and coordinator composition, and rejected expired results. The Bridge's own schema validator already allows the existing-thread action, but the adapter test did not yet prove that a task produced by the adapter is accepted by that real validator.

## Isolated regression

- Build a schema-v2 existing-thread task from the provenance-checked saved thread state.
- Pass the exact serialized task through `eva_local_bridge.validate_task`.
- Freeze only the validator clock to the task creation time so the test isolates the cross-module schema contract rather than wall-clock expiry.
- Assert the validator returns the exact task unchanged, including the action and expected thread identity.
- Add the cycle branch to the portable-core push workflow trigger.

## Scope and verification boundary

Test and CI wiring only. No Bridge dispatch, private staging relay access, ActivationConsumer integration, UI input, local Windows action, stable runtime/scheduler changes, or proof of a real ChatGPT round-trip. No changes to `main`, no merge, secrets, paid services, new dependencies or financial activity.

Draft only. Exact-head CI is required before this cycle is treated as verified.
