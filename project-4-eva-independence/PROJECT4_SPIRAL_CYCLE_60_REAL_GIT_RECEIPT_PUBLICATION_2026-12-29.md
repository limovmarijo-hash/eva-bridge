# Project 4 — Spiral cycle 60: real Git receipt publication and import

Date: 2026-12-29

## Independent gap found

Cycle 59 joined the real ActivationConsumer response-processing path to the Bridge importer, but replaced the consumer's `_publish_receipt` with an in-memory list and replaced the importer's Git reads with a fake. It therefore proved schema compatibility, not the actual producer-to-Git-to-importer path. The Windows workflow also did not execute the new receipt-contract test.

## Isolated correction

- Use a temporary bare Git repository as the only relay and a temporary working clone.
- Seed one synthetic, valid Project 4 completion event on the `results` branch.
- Run the real ActivationConsumer refresh, event lookup, correlation, response validation, state persistence, and `_publish_receipt` Git add/commit/push path.
- Stub only the PowerShell/UI launcher; no browser, ChatGPT account, private relay, or real user session is contacted.
- Read the exact published receipt back from the bare remote, verify the nine-field schema and SHA-256, then fetch the remote-tracking ref and run the real Bridge `Relay.import_gpt_responses` against Git.
- Require the imported inbox receipt to equal the remote receipt.
- Add the focused contract test to the Windows CI job and add this branch to the workflow's push allowlist.

## Evidence boundary

This is a local temporary-Git integration test. It does not prove a private relay, real Chrome/ChatGPT UI interaction, the Lenovo staging Bridge, scheduled activation, or a real ChatGPT round trip. No production source, stable runtime, local Windows configuration, SQLite/Ollama, or `main` changes. Draft only; no merge, secrets, paid services, new dependencies, or financial activity.
