# Project 4 — durable working context

Updated: 2026-12-24 (Europe/Zagreb), 16:43

## Mission — Slobodna EVA

Build a separate, independently hosted AI system, not dependent on ChatGPT/GPT. EVA must have its own application identity and operating constitution, durable knowledge and memory, planning and decision-making, permissioned tool use, execution supervision, recovery, and replaceable model backends. Begin with available open-weight models and a modular architecture that could later host a separately developed foundation model. ChatGPT/OpenAI and other external models are optional providers, never the required foundation.

The long-range objective includes portability between computers/servers, horizontal distribution of workloads, and eventual physical/mobile embodiment with perception, speech, sensors, and safe real-world action.

Portable assets include EVA code, identity/configuration, project registry, operating rules, knowledge, memory, task/event history, adapters, and audit records. ChatGPT's proprietary model weights/internal runtime are not transferable.

## Project boundaries and memory transfer

- Project 1: EVA self-development and continuity experiments.
- Project 2: cryptocurrency research, PAPER only.
- Project 3: Cloudflare activation.
- Project 4: independent EVA application/model/runtime and future embodiment.
- EVA should be able to import the available knowledge and continuity records from Projects 1–3 as contextual knowledge, while keeping their code, objectives, permissions, and workstreams logically separated. Project 4 does not absorb or alter their execution systems.

## Binding user constraints

- All models, APIs, hosting, and services must use free options. No card requirement, paid API, subscription, or paid hosting without explicit user change.
- The initial execution host is the user's Lenovo 81V5 laptop (Ryzen 5 3500U, 8 GB RAM, Vega 8, Windows 10 Home). Keep the core lightweight; local LLM is optional and must be measured on actual hardware.
- Do not modify existing Windows EVA activation automation.
- Do not write to or merge into `main`; work on isolated Project 4 branch and keep PR #1 draft.
- Do not modify the live local SQLite database, Ollama installation, or model files without explicit need and approval.
- Never claim model installation, deployment, tests, or independent operation without direct evidence.
- Keep secrets and private memory out of the public repository.
- Work autonomously on safe repository-level tasks; ask the user only for genuine local-access or approval blockers.

## Architecture

- EVA core on Lenovo: identity/config, project registry, orchestration, task planner, provider selection, permissions, audit, and lightweight scheduling.
- Memory: backend-independent interface; SQLite local transactional store initially; later encrypted, versioned, off-device backups and migration.
- Model interface: local Ollama and replaceable compatible inference providers; external models/tools only when suitable, free, authorized, and privacy-appropriate.
- Tools: explicit allowlist, strict argument schemas, least privilege, approvals for writes/external/system actions, audit and human override.
- Execution: supervised task runner, durable task journal, restart/resume, health checks, and later optional distributed workers.
- Embodiment: simulation first; narrow sensor/actuator API, independent safety controller, movement limits, emergency stop.

## Verified work

### Foundation and memory integrity
- Isolated branch: `eva/project-4-independent-core-2026-12-23`, based on `main`.
- Draft PR #1: https://github.com/limovmarijo-hash/eva-bridge/pull/1. It is open, draft, unmerged, and mergeable. No changes to `main`.
- Standard-library Python core: SQLite memories and per-session conversation history; Ollama and OpenAI-compatible inference adapters; CLI; no arbitrary model-generated shell execution.
- SHA-256 chained event ledger; integrity verification across event history and memory/message tables.
- Consistent-snapshot JSON export, atomic file replacement, strict import preflight, empty-database guard, transactional import and rollback.
- CI run #44 passed 20 tests on Python 3.10–3.13.
- On 2026-12-24 the user synchronized only `eva_core.py` and `tests/test_eva_core.py` from the tested staging commit to the local project. Local Python 3.14.10 passed 20/20 tests and `py_compile`. Backup: `C:\Users\marij\EVA-Automation\Project4-SlobodnaEva\_backups\sync-20261224-163453`.
- The local SQLite database, Ollama, models, and Windows automation were not changed by that synchronization.

### Host/model research
- First execution host is Lenovo 81V5; do not assume it can host a large model.
- User rejected card-required hosting. Do not rely on Oracle Cloud or any provider that requires a card.
- Qwen3 0.6B, 1.7B, and 4B are only candidate models; none is selected or benchmarked on the Lenovo yet.
- Existing local model reported in diagnostics: `qwen2.5:0.5b`; do not install or remove models for the benchmark.
- Fixed 12-prompt Croatian evaluation set and benchmark runner exist. No actual model benchmark result is claimed.

### Supervised autonomy and durable task state (2026-12-24)
- Added `eva_agent.py`: model-generated JSON task plans, exact allowlisted tool names/arguments, permissioned tool registry, explicit approval for write/external/system capabilities, and supervised read-only execution.
- Added `ApprovalGrant`; the supervising interface must supply explicit approval evidence before a gated tool can execute.
- Added a separate SQLite `TaskJournal` for durable plans, step states, approval evidence, results, and audit events. It supports loading plans after restart and resuming unfinished steps.
- The task journal is separate from the existing memory database; no changes to the user's live database.
- Added tests for tool allowlisting, argument validation, approval gating, invented-tool rejection, malformed model output, plan limits, stopping after errors, task persistence, approval audit, and restart/resume.
- GitHub Actions run #59, commit `61b4c2681c09f2d8b5b1d144041cfc9c4466b5b5`: all four Python jobs (3.10–3.13) passed; Python 3.12 log records 38 tests.
- New planner/journal tests have not yet been run on the user's local Python 3.14.10.

## Current genuine blockers

1. Run the new planner/journal test suite locally on Python 3.14.10 without replacing any more original files; use a separate staging directory.
2. The task journal audit is durable but not yet hash-chained/signed; signed checkpoints and encrypted versioned backups remain.
3. No model is selected or benchmarked on the Lenovo. The existing `qwen2.5:0.5b` is the only known installed model; benchmark it before considering any larger model.
4. Verify the existing live memory database read-only using its exact configured path; do not modify it.
5. Add free-first provider capability/cost/privacy scoring and constrained search/research with provenance.
6. Prove cold-start recovery and migration to a clean second host.
7. No always-on service, second host, distributed worker, or robot hardware is configured.

## Immediate development sequence

1. Test the new task journal and planner on local Python 3.14.10 in staging.
2. Benchmark the already-installed Qwen2.5 0.5B using the fixed Croatian set, provided it is already loaded and the host has safe memory headroom; do not install another model.
3. Add provider capability/cost/privacy routing and constrained search with provenance.
4. Add signed checkpoints and encrypted, versioned backups.
5. Prove persistence, cold-start recovery, and migration to a clean second host.
6. Add service supervision and optional multi-host execution.
7. Only after software safety is proven, develop simulation-first perception/speech/actuation interfaces and later physical embodiment.
