# Projekt 4 — Spiralni sustav napretka Eve, ciklus 136

## Neovisni nalaz
The existing-thread continuation adapter could prepare a verified continue_existing_chatgpt_thread_and_send action, but it did not create a durable periodic task. The current event-driven GPT activation consumer remains a different design: it opens a new ChatGPT window and waits for a response. That path does not satisfy the current Slobodna Eva operating rule of reactivating the same conversation every ten minutes without an EVA response/report loop.

## Izolirana dopuna
- Build one Bridge v2 desktop_action task for the confirmed existing thread.
- Derive a deterministic task ID from the confirmed thread ID and the current UTC ten-minute slot. Retries within the same slot produce identical task data and are idempotent at the create-only relay.
- Set task creation to the slot boundary and expiry to the next ten-minute boundary. A delayed task is not replayed in a later slot.
- Require the independently saved, provenance-checked thread identity; missing, stale, malformed, or non-UTC state fails closed before relay submission.
- Submit exactly once through the staging relay. Return only the queued publication receipt.
- Do not open a new ChatGPT window, poll for a GPT response, capture response text, publish EVA reports, or claim that desktop execution succeeded.

## Regression contract
- Same thread and same ten-minute slot produce an identical task and task ID.
- The next slot produces a different task ID and starts exactly when the previous task expires.
- The payload uses only the existing-thread action and the independently confirmed expected thread ID.
- A submit-only relay is sufficient; no response/status polling method is required.
- The real staging relay validator accepts the generated Bridge v2 task.
- Missing confirmed thread state prevents all relay writes.

## Boundaries and current limitation
This is a repository-only staging adapter. It is not connected to ActivationConsumer, the stable ten-minute Windows task, or the stable Local Bridge; no scheduler was installed or changed, and no local Lenovo action was performed. It requires an already existing confirmed thread-state file. The current state store still obtains that provenance from a prior response-received receipt, so provisioning the initial state without a response remains a separate read-only UIA/identity-provenance task. Until that state exists and a supervised staging end-to-end test passes, this cycle does not claim that periodic activation is operational.

No changes to main, stable Bridge/activation/scheduler/database/model, secrets, paid services, new dependencies, or financial activity. Draft only.

## Verification gate
Require exact-head Project 4 portable-core Python 3.10–3.14 and Windows CI. Confirm the new deterministic-slot, missing-state, submit-only, and real-relay schema tests execute. Keep the 24-job cycle-135 result as prior evidence only; it does not verify this new cycle.
