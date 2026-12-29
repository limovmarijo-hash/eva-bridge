# Project 4 — Spiral cycle 61: reject a tampered Git response receipt

Date: 2026-12-29

## Independent next gap

Cycle 60 verified that the real ActivationConsumer can publish a correlated response receipt through Git and that the real Bridge importer can read the unchanged receipt. The positive path did not yet exercise a relay-side mutation between publication and import.

## Isolated adversarial regression

- Reuse the cycle-60 temporary bare Git relay and synthetic completion event.
- Run the real consumer response-processing and receipt-publication path with only the PowerShell/UI launcher stubbed.
- Import the published receipt successfully and verify exact equality.
- Mutate only the response text in the Git relay while deliberately retaining the original SHA-256.
- Push and fetch the changed remote-tracking ref, then run a fresh real Bridge importer against a fresh inbox.
- Require zero imported receipts and require that the inbox directory is not created.

## Evidence boundary

This proves fail-closed rejection of this synthetic hash-mismatch mutation in the temporary bare-Git integration path. It does not prove a private relay, real Chrome/ChatGPT UI, Lenovo staging Bridge, scheduled activation, or a real ChatGPT round trip. No production source, stable runtime, local Windows configuration, SQLite/Ollama, or `main` changes. Draft only; no merge, secrets, paid services, new dependencies, or financial activity.
