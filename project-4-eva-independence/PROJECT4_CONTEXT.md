# Project 4 — durable working context

Updated: 2026-12-24 (Europe/Zagreb), 16:40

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
- Execution: supervised task runner, restart/recovery, health checks, and later optional distributed workers.
- Embodiment: simulation first; narrow sensor/actuator API, independent safety controller, movement limits, emergency stop.

## Verified work

### Foundation and memory integrity
- Isolated branch: `eva/project-4-independent-core-2026-12-23`, based on `main`.
- Draft PR #1: https://github.com/limovmarijo-hash/eva-bridge/pull/1. It is open, draft, unmerged, and mergeable. No changes to `main`.
- Standard-library Python core: SQLite memories and per-session conversation history; Ollama and OpenAI-compatible inference adapters; CLI; no arbitrary model-generated shell execution.
- SHA-256 chained event ledger; integrity verification across event history and memory/message tables.
- Consistent-snapshot JSON export, atomic file replacement, strict import preflight, empty-database guard, transactional import and rollback.
- CI run #44 passed 20 tests on Python 3.10–3.13.
- On 2026-12-24 the user synchronized only `eva_core.py` and `tests/test_eva_core.py` from the tested staging commit to the local project. Local Python 3.14.10 then passed 20/20 tests and `py_compile`. Backup of replaced local files: `C:\Users\marij\EVA-Automation\Project4-SlobodnaEva\_backups\sync-20261224-163453`.
- The local SQLite database, Ollama, models, and Windows automation were not changed by that synchronization.

### Host/model research
- First execution host is Lenovo 81V5; do not assume it can host a large model.
- User rejected card-required hosting. Do not rely on Oracle Cloud or any provider that requires a card.
- Qwen3 0.6B, 1.7B, and 4B are only candidate models; none is selected or benchmarked on the Lenovo yet.
- Fixed 12-prompt Croatian evaluation set and benchmark runner exist. No actual model benchmark result is claimed.

### New supervised autonomy milestone (2026-12-24)
- Added `eva_agent.py`: model-generated JSON task plans, exact allowlisted tool names/arguments, a permissioned tool registry, explicit approval for write/external/system capabilities, and a task supervisor that runs read-only steps and pauses at approval boundaries.
- Added narrow memory recall (read) and memory remember (write, approval-gated) tool adapters.
- Added tests for tool allowlisting, argument validation, approval gating, invented-tool rejection, malformed model output, plan limits, and stopping after errors.
- Added `SUPERVISED_AUTONOMY_MILESTONE.md` documenting scope and next steps.
- This is a supervised orchestration foundation, not yet a persistent task journal, always-on agent, self-modifying system, or deployed independent operation.
- CI run #50/#51 was observed queued/in progress for commit `81773fc77d6336814f6640d9acd5bc2ae6aa5267`; final result must be checked before claiming the new tests pass.

## Current genuine blockers

1. The new planner/supervisor needs CI confirmation and later a local Python 3.14.10 test run.
2. Task plans, step state, approvals, and audit trail are currently in-process; next implement a durable task journal and restart recovery.
3. No model is selected or benchmarked on the Lenovo. Need inspect installed Ollama models and run the fixed Croatian benchmark against candidates already available, without installing/uninstalling models until hardware headroom is assessed.
4. The local database has not yet been verified using the new core; verification must be read-only and use the exact configured database path.
5. Encrypted, versioned backups, private off-device synchronization, provider capability/cost/privacy scoring, constrained search, and cold-start migration remain to be implemented and tested.
6. No always-on service, second host, distributed worker, or robot hardware is configured.

## Immediate development sequence

1. Confirm CI for the new supervised planner/tool registry.
2. Add a durable task journal with task/step states, approval decisions, and append-only audit events; test restart/resume and tamper/failure cases.
3. Add provider capability/cost/privacy scoring and safe fallback across free local/external providers.
4. Integrate a constrained search/research tool behind permissions and provenance capture.
5. Inspect current local Ollama models and benchmark on the Lenovo using the fixed Croatian set; choose only from measured results.
6. Prove persistence, cold-start recovery, and migration to a clean second host.
7. Add service supervision and optional multi-host execution.
8. Only after software safety is proven, develop simulated perception/speech/actuation interfaces and later physical embodiment.
