# Project 4 — EVA Independence

Mission: progressively build EVA as a portable AI system that can run outside ChatGPT/GPT, retain durable state, use a replaceable inference backend, and eventually connect to a physical platform.

Separate from Project 1 (self-development/continuity), Project 2 (crypto PAPER), and Project 3 (Cloudflare activation).

## Transfer boundary
Portable: EVA application code, operating rules, project knowledge, memory database, task/event history, tool adapters, configuration and tests.
Not transferable from ChatGPT: proprietary GPT model weights, internal runtime, hidden implementation, or this ChatGPT session as a running process. A separate EVA needs an independently available model/runtime.

GitHub stores source and version history; it is not a continuously running AI server. A PC, VPS, or other compute host is required.

## First deliverable
The standard-library-only Python prototype in eva_core.py provides SQLite memory and conversation history plus replaceable HTTP adapters for Ollama and OpenAI-compatible inference. It does not execute arbitrary commands, modify its own code, or run in the background.

## Quick start
Python 3.10+ recommended; no third-party packages required.

    python eva_core.py init
    python eva_core.py remember "Project 4 builds an independent EVA system."
    python eva_core.py recall "independent EVA"

Local Ollama example:

    python eva_core.py chat --provider ollama --base-url http://127.0.0.1:11434 --model YOUR_INSTALLED_MODEL

OpenAI-compatible endpoint:

    EVA_API_KEY=... python eva_core.py chat --provider openai-compatible --base-url https://YOUR-ENDPOINT/v1 --model YOUR_MODEL

Never commit API keys, passwords, private SSH keys, personal data, or production databases.

## Croatian model benchmark

A fixed 12-prompt Croatian evaluation set and a one-shot benchmark runner are included:
- `benchmarks/croatian_eval.json` contains prompts and manual scoring rubrics.
- `benchmark_model.py` sends every prompt as an independent request and records raw output, latency, host/runtime metadata, model/provider, and prompt-set SHA-256.
- The runner does not assign an automatic quality score; compare outputs manually against the rubric.

Example against a local Ollama endpoint:

    python benchmark_model.py --provider ollama --base-url http://127.0.0.1:11434 --model qwen3:1.7b --output ./benchmark-results/qwen3-1.7b.json

Run the exact same prompt set for each candidate and retain the output files. Do not compare models using different prompts or context. The benchmark can be run on the eventual ARM64 host; it has not yet been run against any model in this project.

## Status
This is a first executable foundation, not an independent intelligence yet. It requires a reachable model endpoint. No user PC, phone, or server has been provisioned or deployed by this change.

Milestones:
1. Run automated tests on a real Python environment.
2. Select and benchmark an open model against hardware, latency, quality, and license.
3. Add provenance-aware memory import/export, backups, and tamper-evident event chaining.
4. Add constrained tools with explicit permissions and audit logs.
5. Deploy to a user-controlled host with supervision, monitoring, and recovery.
6. Design a hardware abstraction layer for sensors, speech, mobility, and robot safety.

Model output is untrusted. No model-generated command execution is implemented. Future tools must be allowlisted, permission-scoped, logged, and independently tested.


## Memory integrity and migration (prototype v2)

The core records memory/message creation events in a SHA-256 hash chain and supports:
- `python eva_core.py verify` — validate the hash chain, known event types, event payload structure, and one-to-one correspondence with the memory/message tables.
- `python eva_core.py export ./eva-backup.json` — export memories, conversation records, and event history from one consistent SQLite read snapshot, protected by a canonical SHA-256 checksum. The completed export is written to a temporary file and atomically moved into place.
- `python eva_core.py import ./eva-backup.json` — validate the package structure, checksum, event types, hash chain, and cross-table relationships in a disposable in-memory database before touching the destination. The import then uses one `BEGIN IMMEDIATE` transaction and performs a final integrity check before commit. Any failure rolls back all imported rows. Import refuses to merge into or overwrite a non-empty database.
- Every SQLite connection is closed deterministically; the connection context commits on success and rolls back on exceptions.

Example migration:
1. Stop the EVA process before copying the live SQLite database, or use the JSON export command.
2. Transfer the export securely to the destination host.
3. Create a fresh database and import the export.
4. Run `verify` and compare record counts.
5. Keep the original database and export as a rollback copy until the destination is validated.

**Security limitation:** a hash chain and unkeyed export checksum detect accidental corruption and unsophisticated edits; they do not prove who created the data and cannot stop an attacker who can rewrite the entire database and recompute hashes. A future release needs signed checkpoints (private signing key kept outside the repository), encrypted backups, access controls, and independent backup copies. Do not treat this prototype as an immutable or tamper-proof archive.


## Supervised planning and durable task recovery

`eva_agent.py` adds a first supervised orchestration layer:
- `ModelTaskPlanner` asks the configured model for a constrained JSON plan.
- `ToolRegistry` exposes only explicitly registered tools with strict argument allowlists.
- `TaskSupervisor` executes read-only steps and pauses before write, external, or system actions until the supervising interface supplies an `ApprovalGrant`.
- `TaskJournal` stores plans, step states, approval evidence, results, and audit events in a separate SQLite file. A process can reload a task and resume unfinished steps after restart.

This task journal is separate from the existing memory database. It is not yet a signed or tamper-evident audit archive, and this milestone is supervised execution rather than a continuously running agent. Model output never becomes shell or Python code.
