# Project 4 — durable working context

Updated: 2026-12-24 (Europe/Zagreb)

## Mission — Slobodna EVA

Build a separate, independently hosted AI system, not dependent on ChatGPT/GPT. EVA owns its identity, operating constitution, project registry, durable knowledge and memory, planning, permissions, supervised execution, audit, recovery, and replaceable model backends. Begin with free/open models. External models and services are optional providers, never the required foundation.

Long-range goals: portable migration between hosts, horizontal/distributed compute, and eventually safe physical embodiment with perception, speech, sensors, and real-world interaction.

## Project boundaries

- Project 1: EVA self-development and continuity experiments.
- Project 2: cryptocurrency research, PAPER only.
- Project 3: Cloudflare activation.
- Project 4: independent EVA application/model/runtime and future embodiment.
- Project 4 may import available records from Projects 1–3 as contextual knowledge, without absorbing or altering their code, permissions, or active workstreams.

## Binding constraints

- All models, APIs, hosting, and services must be free. No paid API, subscription, card requirement, or paid hosting without explicit user change.
- Initial execution host: Lenovo 81V5, Ryzen 5 3500U, 8 GB RAM, Vega 8, Windows 10 Home. Keep core lightweight; measure local models before selecting or installing anything larger.
- Do not modify Windows EVA activation automation.
- Do not merge into `main`; isolated Project 4 branch only; PR #1 remains draft.
- Do not modify live local SQLite database, Ollama installation, or model files without explicit need and approval.
- No secrets or private memory in the public repository.
- Model output is untrusted. No generic shell/Python tool or arbitrary self-modification.
- Work autonomously on safe repository-level tasks; ask only for genuine local-access or approval blockers.

## Architecture

- Core: identity/config, project registry, orchestration, planner, provider selection, permissions, audit, lightweight scheduling.
- Memory: backend-independent interface; SQLite transactional store initially; encrypted/versioned off-device backups and migration later.
- Models: replaceable local Ollama and compatible inference providers.
- Routing: free-first, local-first, capability-aware, availability-aware, privacy-aware; external use is opt-in and non-public data requires separate data-sharing approval.
- Tools: explicit allowlist, strict argument schemas, least privilege, approval for write/external/system actions.
- Execution: supervised task runner, durable task journal, restart/resume, health checks; distributed workers later.
- Embodiment: simulation first, narrow sensor/actuator API, independent safety controller, movement limits, emergency stop.

## Verified work

### Memory integrity and core
- Branch: `eva/project-4-independent-core-2026-12-23`, based on `main`.
- Draft PR #1: https://github.com/limovmarijo-hash/eva-bridge/pull/1. Open, draft, unmerged; no changes to `main`.
- SQLite memory/session history, Ollama and OpenAI-compatible adapters, CLI.
- SHA-256 event chain, strict ledger checks, consistent-snapshot export, strict import validation, transactional rollback.
- Local Python 3.14.10: 20/20 core tests passed after synchronization. Backup: `C:\Users\marij\EVA-Automation\Project4-SlobodnaEva\_backups\sync-20261224-163453`.

### Supervised autonomy
- `eva_agent.py`: constrained JSON plans, exact allowlisted tools/arguments, approval gates, supervised read-only execution.
- Separate SQLite `TaskJournal`: durable plans, step states, approval evidence, results, audit events, restart/resume.
- GitHub CI run #64/#65 on commit `0512ee56afb2d6ceff9db45c510f456b85bc85cf`: all four Python 3.10–3.13 jobs passed.
- User's local Python 3.14.10 isolated staging: 38/38 tests passed, including all planner and task-journal tests. No original files, live database, Ollama, or models changed.

### Provider selection (new)
- Added `provider_router.py` with deterministic selection and fallback ordering.
- Excludes paid/unknown-cost providers in free-only mode; filters unavailable providers and missing capabilities.
- Prefers local providers; external providers require explicit per-request allowance. Internal/private data additionally require explicit data-sharing approval.
- Router is advisory only: it does not call endpoints, transmit prompts, load models, or spend money.
- Added focused tests; CI validation is pending.
- No provider has yet been selected from a measured quality/latency benchmark. Existing local `qwen2.5:0.5b` was not already loaded or had insufficient RAM headroom during the last benchmark attempt, so the benchmark was safely skipped. No model was loaded or installed.

## Remaining priorities

1. Validate provider routing in CI and locally; then add constrained research/search tools with provenance and independent verification.
2. Benchmark existing local model only when already loaded and adequate RAM headroom exists.
3. Add signed checkpoints and encrypted, versioned backups.
4. Verify live memory database read-only, without modifying it.
5. Prove cold-start recovery and migration to a clean second host.
6. Add service supervision, optional multi-host scheduling, and later simulation-first embodiment.

## Honest limitations

EVA is a supervised software foundation, not yet a continuously operating autonomous agent or a fully independent intelligence. There is no selected/benchmarked model, always-on service, provisioned second host, distributed worker, or robot hardware. Task journal audit events are durable but not yet cryptographically chained or signed.
