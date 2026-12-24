# Project 4 — durable working context

Updated: 2026-12-24 (Europe/Zagreb)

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

## Current blockers
1. No GitHub Actions run is visible for the branch. Possible causes include Actions disabled, workflow permissions/settings, or run not yet created; not yet diagnosed.
2. No access in this session to the user's Windows PC, Android device, or a provisioned server. Cannot install or execute EVA there.
3. No target host hardware specifications, deployment budget, or hosting choice is available.
4. No inference model has been selected or benchmarked against the actual target hardware.
5. The prototype is a foundation only; it is not yet a continuously operating autonomous agent.

## Next actions
1. Diagnose why the Project 4 workflow has no run and obtain a real test result.
2. Add model adapter tests with mocked HTTP responses and persistence/export integrity tests.
3. Select model candidates only after target hardware is known; compare license, RAM/VRAM, Croatian performance, context size, latency, and cost.
4. Implement versioned memory export/import and tamper-evident append-only event records.
5. Add a permissioned tool registry and supervised task runner.
6. Deploy on a controlled host and prove cold start, persistence, restart recovery, and operation with ChatGPT disconnected.
7. Only then plan robot/sensor integration, simulation, and independent safety controls.
