# Project 4 — Spiral cycle 39: existing-thread UIA acceptance

## Finding

Cycle 38 builds and validates a short-lived schema-v2 task from provenance-checked saved thread state. The Bridge capability already contains a fail-closed UIA route gate, but the capability-level tests did not independently assert its expected-thread binding and returned HWND/thread checks.

## Isolated verification

- Add tests for the generated UIA script's /c/<thread_id> route requirement and expected-ID binding.
- Reject an observed thread ID that differs from the saved expected ID.
- Reject a returned HWND that differs from the requested foreground window.
- Reject invalid expected IDs before launching PowerShell.
- Reject an unverified conversation route.
- Document the exact schema-v2 existing-thread action and its fail-closed evidence in BRIDGE_TASK_PROTOCOL.md.

## Boundaries

Tests validate the Python-to-PowerShell contract and result gate only. Hosted CI does not prove a real local Chrome UIA interaction, successful Enter delivery, same-thread round-trip, or staging relay dispatch. No production Bridge implementation, ActivationConsumer, scheduler, stable ten-minute activation, local Windows configuration, SQLite/Ollama data, or main branch is changed.

Draft only; no merge, local install, paid services, new dependencies, secrets, or financial activity.
