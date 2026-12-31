# Slobodna Eva — Spiral cycle 284: retry durable response receipt without reactivation

## Finding

ActivationConsumer persists a verified response locally before publishing its public receipt. If receipt publication fails after that durable state write, the next poll sees local status response_received but previously had no recovery branch for that status. It could read the event and launch GPT again, duplicating an already completed activation.

## Change

Treat local response_received state as authoritative proof that activation already completed. On a later poll with no remote receipt, validate the stored correlation ID, thread ID and SHA-256, then retry only the receipt publication. Persist the original receipt timestamp for deterministic recovery. Do not reread/relaunch the activation event. Invalid stored receipt state fails closed.

## Verification

Exact-head CI compiles the consumer and runs the complete consumer unit test module on Python 3.10–3.14 and Windows. A new fault-injection regression makes the first receipt publication fail after the response is persisted, then proves the next poll publishes the receipt without a second activation launch.

## Safety and scope

Only activation-consumer receipt recovery, one fault-injection regression, this cycle note, and the exact-head workflow. No activation script, Bridge dispatch, scheduler, Chrome/UIA automation, SQLite, Ollama, stable local runtime, credentials, paid services or dependencies are changed. No receipt is published with response text.

Draft/unmerged; stacked directly on Project 4 Spiral cycle 283 (#612), not main. No merge to main.
