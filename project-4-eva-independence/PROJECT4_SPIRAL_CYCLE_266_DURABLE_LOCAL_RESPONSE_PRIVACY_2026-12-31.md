# Slobodna Eva — Spiral cycle 266: verify durable local response privacy

Cycle 265 restored the verified GPT response body to the local activation state and removed it from the public receipt. Source inspection of the cycle-265 regression suite showed that the relevant tests replaced the consumer's state loader with an in-memory dictionary. They checked the state object but did not independently prove that the full response survived serialization to the configured local state file.

This test-only cycle adds one end-to-end-at-the-consumer-boundary regression using the real `_state()` loader and the existing atomic state writer. It supplies a synthetic correlated response, runs `process_one()` with only external activation/refresh/publish boundaries stubbed, then reopens the actual state file and verifies:
- the complete verified response text is present in the persisted local event record;
- `response_verified` is true and the persisted SHA-256 digest matches the exact UTF-8 response;
- the emitted public receipt reports `response_received`, carries the matching digest, and contains no `response_text` field.

No production code is changed. No live GPT activation, Bridge task, scheduler, Chrome/UIA interaction, focus, typing, Enter, navigation, message send, remote receipt push, SQLite, Ollama or local runtime is used or changed. No dependencies, secrets, paid services or archive downloads are introduced.

## Verification gate
Run the exact cycle-266 head on Python 3.10–3.14 and Windows/PowerShell. Inspect the executed test name in the CI log, not just the aggregate count. Preserve all prior receipt-validation, malformed-envelope, duplicate-key and launcher-recovery regressions.

Draft/unmerged; stacked directly on Spiral cycle 265, not `main`. No merge to `main`.
