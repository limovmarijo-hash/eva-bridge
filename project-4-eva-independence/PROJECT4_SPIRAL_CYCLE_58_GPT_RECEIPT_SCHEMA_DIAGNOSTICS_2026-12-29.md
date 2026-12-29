# Project 4 — Spiral cycle 58: safe GPT receipt schema diagnostics

Date: 2026-12-29
Builds on Spiral cycle 57 / PR #215.

## Trigger and static diagnosis

The observed Local Bridge warning `gpt_response_rejected ... reason=invalid_gpt_response_receipt` is emitted at the exact-key-set check in `Relay.import_gpt_responses`. That reason means the parsed response receipt has at least one missing or unexpected top-level field; it is raised before timestamp, response text, hash, or thread-ID validation.

The current `ActivationConsumer` response-received publisher constructs the nine-field schema expected by the current Bridge importer:
`schema_version`, `event_id`, `correlation_id`, `status`, `recorded_at`, `response_received_at`, `response_sha256`, `response_text`, and `thread_id`.

Static agreement between current source files does not establish which receipt the user's historical staging log rejected. A stale receipt, mixed installed versions, or a different producer remains possible; the exact cause cannot be selected without the rejected receipt's field names.

## Bounded change

- Keep exact schema validation unchanged and fail closed.
- For this one schema-mismatch reason, log only sanitized missing/unexpected field names.
- Never log receipt values, response text, hashes, thread IDs, correlation IDs, or other payload contents.
- Keep existing per-event/reason warning deduplication.
- Add regressions for both an unexpected legacy field and a missing required field; assert sensitive field values are not written to logs and rejected receipts are not imported.

## Evidence boundary

This improves diagnostics for a future staging observation; it does not retroactively identify the old rejected receipt or prove that local Bridge import now succeeds. CI is the only validation in this PR. No live relay, user's local machine, UI input, scheduler, or ChatGPT round-trip is exercised.

No `main` or stable runtime changes. Draft only; no merge, local deployment, secrets, paid services, new dependencies, or financial activity.
