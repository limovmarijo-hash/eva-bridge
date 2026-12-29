# Project 4 — Spiral cycle 62: bind response metadata to the receipt digest

Date: 2026-12-29

## Independent next gap

Cycle 61 rejected a changed response body when the old response-body SHA-256 was retained. The importer still hashed only `response_text`, leaving security-relevant receipt metadata (especially `thread_id`) outside that integrity check. A metadata-only edit could therefore preserve the body hash and pass validation.

## Isolated hardening

- Keep `response_sha256` as the digest of response text for compatibility and diagnostics.
- Add `receipt_sha256`, computed over the complete canonical response-receipt object excluding only `receipt_sha256` itself.
- Validate the full-receipt digest before writing to the local inbox when the new field is present.
- Preserve the exact legacy receipt schema for already-installed consumers; legacy body-hash-only receipts remain compatible.
- Extend the real producer → temporary bare Git relay → real importer integration test.
- Mutate only `thread_id`, retain the valid response-body digest and original full-receipt digest, and require zero imports and no inbox creation.
- Wire the branch into the portable-core workflow.

## Security boundary

The full-record digest detects accidental or partial mutation of any receipt field. It is an unkeyed SHA-256 digest, **not an authenticity signature**: an actor able to rewrite the relay and recompute the digest can still forge a receipt. No claim of protection against a malicious authorized relay writer is made. A future authenticated trust mechanism requires a separately reviewed key/signature design and must not place secrets in GitHub. Legacy receipts from older consumers do not carry the full-record digest and therefore retain their earlier, narrower integrity guarantee.

## Scope

Portable core, one focused integration regression, and CI wiring only. No private relay, real Chrome/ChatGPT UI, Lenovo staging Bridge, scheduled activation, local Windows configuration, SQLite/Ollama, or `main` changes. Draft only; no merge, secrets, paid services, new dependencies, or financial activity.
