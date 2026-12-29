# Project 4 — Spiral cycle 63: prevent receipt digest field-removal downgrade

Date: 2026-12-29

## Independent gap

Cycle 62 added a full-record digest while keeping the legacy and new response receipts on schema version 1. The importer accepted either the exact legacy body-hash-only shape or the new digest-bearing shape. Consequently, deleting only `receipt_sha256` from a new receipt made its remaining shape indistinguishable from a legacy receipt and bypassed the full-record check.

## Isolated correction

- Keep schema version 1 as the exact legacy body-hash-only contract.
- Emit schema version 2 for newly produced `response_received` receipts.
- Require `receipt_sha256` for schema version 2 and reject a v2 receipt if that field is removed.
- Keep exact v1 legacy receipts importable for already-installed consumers.
- Carry all canonical receipt fields through local inbox validation so the digest is checked again before thread identity is persisted.
- Validate the full-record digest in the thread-identity provenance boundary.
- Extend the real producer → temporary bare Git relay → real importer integration test with both digest mutation and digest-field removal, plus an exact legacy v1 compatibility case.
- Update the staging installer to pin the exact new Bridge source commit/blob and retain the installer-integrity regression.

## Verification boundary

The new check prevents a simple field-removal downgrade while the receipt retains schema version 2. Because exact v1 compatibility is intentionally retained, a writer able to rewrite both the version marker and receipt fields can still present a forged legacy-shaped receipt. The unkeyed digest is not an authenticity signature and does not authenticate a writer who can rewrite the relay. This cycle does not claim malicious-writer protection.

## Scope

Portable Project 4 code/tests/CI and staging installer pin only. No private relay, real Chrome/ChatGPT UI, Lenovo staging Bridge, scheduled activation, local Windows configuration, SQLite/Ollama, or `main` changes. Draft only; no merge, secrets, paid services, new dependencies, or financial activity.
