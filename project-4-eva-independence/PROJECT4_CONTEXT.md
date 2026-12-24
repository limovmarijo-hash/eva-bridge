# Project 4 — durable working context

Updated: 2026-12-24 (Europe/Zagreb), 16:35

## Mission
Build EVA as a separate, independently hosted AI system, not dependent on ChatGPT/GPT. Portable elements include EVA's application code, operating rules, project knowledge, external memory, orchestration, adapters, and configuration. The proprietary ChatGPT/GPT model weights and internal runtime cannot simply be copied out. The independent system must use a separately available model/runtime.

Long-range objective: make the software portable to a user-controlled server and eventually connect it to a physical/mobile body with perception, speech, and safe real-world action.

## Project boundaries
- Project 1: EVA self-development and continuity experiments.
- Project 2: cryptocurrency research, PAPER only.
- Project 3: Cloudflare activation.
- Project 4: independent EVA application/model/runtime and future embodiment.
Do not merge these project scopes.

## User constraints
- Do not modify the existing Windows activation automation.
- Do not write to or merge into main as part of this work; use an isolated branch and draft PR.
- Do not claim server deployment, model installation, test success, or independent operation without direct evidence.
- Keep secrets out of GitHub.
- Work autonomously on safe repository-level tasks; report only genuine external blockers.

## Verified work on 2026-12-23
- Created isolated branch: eva/project-4-independent-core-2026-12-23, based on main.
- Added a first Python portable core using only the standard library:
  - SQLite persistent memory and per-session conversation history.
  - HTTP inference adapters for Ollama and OpenAI-compatible endpoints.
  - CLI for init, remember, recall, and chat.
  - No model-generated shell execution, autonomous self-modification, or background process.
- Added three unit tests for memory retrieval, session isolation, and rejecting empty memories.
- Added architecture and milestone documentation.
- Added branch-scoped GitHub Actions workflow for Python 3.10–3.13.
- Re-fetched all principal source files from the branch after writing them; GitHub returned content and blob SHAs.
- Opened draft PR #1 against main. It is not merged.
- The earlier workflow run supplied by the user (run 51434263234) was inspected: all four Python matrix jobs (3.10, 3.11, 3.12, 3.13) completed successfully, including unit tests and syntax check.
- Follow-up work on 2026-12-24 adds a SHA-256 chained event ledger for memory/message creation, ledger verification, JSON export/import with checksum and empty-database import guard, plus tests for tamper detection, migration, checksum rejection, non-empty DB refusal, and both model adapters.
- Added cross-checks in `verify_ledger()` so the hash-chained memory/message events must match the actual SQLite memory and message tables.
- Added tests for direct memory-row tampering and missing message events.
- GitHub Actions run #17 (51549095841), commit d85db17b531d5340fce8f71ecaabed0ac6a0c08d, completed successfully on Python 3.10, 3.11, 3.12, and 3.13. Both unit tests and syntax checks passed in all four jobs.
- Added HOST_AND_MODEL_EVALUATION.md with a free-first OCI Ampere A1 plan and a provisional Qwen3 1.7B Q4_K_M pilot candidate; 0.6B and 4B are comparison candidates. No model or server has been provisioned or benchmarked.

## Research update on 2026-12-24
- Prior discussion established the working name **Slobodna Eva** and a free-first hosting assumption.
- Oracle OCI Always Free currently documents Ampere A1 ARM compute up to 2 OCPUs / 12 GB RAM and 200 GB Always Free block storage; the home-region and capacity constraints apply.
- Ollama documents an ARM64 Linux package and systemd service.
- Qwen3 1.7B Q4_K_M (about 1.4 GB in Ollama's catalogue) is the provisional first model candidate; Qwen3 0.6B (about 523 MB) and 4B (about 2.5 GB) are comparison candidates. Model weights are Apache 2.0 according to vendor listings and Qwen's published model information.
- Qwen's multilingual claims do not establish Croatian quality. A fixed Croatian acceptance benchmark is required before selecting a model.
- Full rationale and sources: HOST_AND_MODEL_EVALUATION.md.
- Added a fixed 12-prompt Croatian evaluation set at `benchmarks/croatian_eval.json` and `benchmark_model.py`, which sends independent one-shot requests and records raw outputs, latency, runtime/host metadata, and a prompt-set hash for manual scoring.
- Added benchmark usage to README. The runner has not yet been executed against a real model endpoint.
- CI run #25 (51549382709), commit 473d03d824b870bcf0e448e7fe3c2fd4c4374e60, passed on all four Python versions; this includes the new benchmark-runner unit test and syntax check.

## Faza 1 — pouzdana memorija i oporavak (verified repository work, 2026-12-24)
- Local Windows copy was reported by the user to have deterministic SQLite connection closing through `@contextmanager`; the two regression tests `test_connection_closes_after_success` and `test_connection_closes_and_rolls_back_after_exception` were ported to the isolated GitHub branch.
- The GitHub core now uses a single SQLite read transaction for export data and ledger verification, so memories/messages/events come from one consistent snapshot.
- Export writes to a uniquely named temporary file and uses `os.replace` to avoid leaving a partially written destination file.
- Import validates the envelope/schema/checksum, row structure, known event types, hash chain, and event-to-table correspondence in a disposable in-memory SQLite database before modifying the target.
- Import uses `BEGIN IMMEDIATE`, verifies the inserted state before commit, and rolls back all imported rows if any insert or verification fails.
- `verify_ledger()` now rejects unknown event types, malformed event payloads, duplicate event-to-record IDs, invalid message roles, and inconsistent memory/message tables.
- Added regression coverage for connection closing/rollback, concurrent-write snapshot consistency, unknown event type rejection, and rollback after a mid-import failure.
- Import preflight now requires exact record key sets and validates text fields, timestamps, sequence values, and message roles before staging rows in the validation database.
- Added regression coverage for malformed record schemas, malformed event payloads, and unknown event types in both verification and import.
- Latest code commit: `90824ace5213d5da0cab1e41fff3c44637be8145`.
- GitHub Actions run #44 (`51614840378`) completed successfully on Python 3.10, 3.11, 3.12, and 3.13. All four matrix jobs passed unit tests and CLI syntax compilation; the Python 3.12 log confirms 20 tests passed.
- Draft PR #1 remains open, unmerged, and mergeable. No changes were made to `main`.
- The user's local Python 3.14.10 copy previously passed 14/14 tests after the connection lifecycle fix. The later export/import hardening on GitHub has not yet been synchronized to or tested on the local copy.

## Current blockers
1. The newest GitHub memory/export/import changes still need to be synchronized into the local Windows project without overwriting local-only work, then tested on Python 3.14.10.
2. No access in this session to the user's Windows PC or Android device; local file synchronization and local-runtime verification require the user's machine.
3. No model has been selected or benchmarked against the Lenovo hardware. The Croatian benchmark runner exists, but no real-model benchmark result is claimed.
4. The prototype is a foundation, not yet a continuously operating autonomous agent. Signed checkpoints, encrypted backups, remote backup synchronization, permissions/tool registry, and supervised task execution remain future work.

## Next actions
1. Prepare a non-destructive local synchronization package that preserves the user's local connection-lifecycle changes and backups.
2. Run the complete updated test suite on the user's Python 3.14.10 environment and compare it with GitHub CI.
3. Add tests for malformed record schemas and any additional recovery edge cases discovered during review.
4. Design signed checkpoints and encrypted, versioned backups before adding a remote backup adapter.
5. Add a permissioned tool registry and supervised task runner.
6. Prove cold start, persistence, restart recovery, and migration on the local host before considering a second host.
7. Only then plan robot/sensor integration, simulation, and independent safety controls.
