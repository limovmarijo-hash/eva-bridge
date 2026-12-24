# Project 4 — EVA Independence

Mission: build Slobodna EVA as a portable AI system that can run independently of ChatGPT/GPT. EVA is to own its identity, operating rules, project registry, durable memory/knowledge, planning, permissioned tool use, execution supervision, audit, recovery, and replaceable model backends. Long-term goals include migration between hosts, distributed compute, and safe physical embodiment.

Separate from Project 1 (self-development/continuity), Project 2 (crypto PAPER), and Project 3 (Cloudflare activation). Project 4 may import their available records as contextual knowledge without merging their code, permissions, or active workflows.

## Transfer boundary

Portable: EVA application code, identity/configuration, project knowledge, memory database, task/event history, tool adapters, and audit records. ChatGPT's proprietary model weights/internal runtime and this ChatGPT session as a running process are not transferable.

GitHub stores source and version history; it is not a continuously running AI server. An independently controlled computer/server and model runtime are required.

## Core

The standard-library Python implementation includes:
- SQLite memory and per-session conversation history.
- Replaceable Ollama and OpenAI-compatible inference adapters.
- SHA-256 memory/message event ledger; integrity verification across event history and stored rows.
- Consistent-snapshot JSON export, strict import preflight, transactional import, and rollback.
- Model-proposed task plans, exact allowlisted tools/arguments, permission-gated execution, and a separate durable task journal with restart/resume.
- Free-first, privacy-aware provider selection in `provider_router.py`, connected through `routed_model.py` to the planner's existing `.chat(messages)` interface. It filters by verified cost, capability, availability, locality, and explicit external-data approval; tries eligible fallbacks after provider failures; and supports explicit per-request routing policy.
- `build_routed_model_client` constructs existing `eva_core.ModelClient` adapters only from explicitly supplied endpoint configuration. It does not discover endpoints, load models, or store credentials.
- `research.py` provides a constrained research engine with secret-bearing query rejection, bounded result/content sizes, source timestamps, SHA-256 content hashes, duplicate-publisher filtering, and an explicit insufficient-evidence status. `create_free_public_research_engine()` wires the built-in DuckDuckGo HTML search adapter to `safe_web.py`, which uses HTTPS only, checks all DNS answers are public, connects to the checked IP, preserves TLS hostname verification, rejects redirects, and accepts only HTML/plain text. Its `research.search` tool requires supervisor approval before any search/fetch operation. Retrieved content is untrusted; publisher-domain diversity is only a heuristic, not proof of independent corroboration.
- `assess_claim` accepts a separately supplied reviewer, then rejects fabricated source IDs and supported/refuted verdicts that lack the configured number of distinct publisher domains. Its verdicts are explicitly provisional; source-domain diversity does not establish truth or editorial independence.
- `source_quality.py` adds claim-specific source reviews across authority, directness, methodology, currency, relevance, transparency, and balance. Each non-null rating must include an exact quotation found in the retrieved source; unknown dimensions reduce coverage and can force an `insufficient_data` result. Scores are weighted, explainable evidence appraisals—not probabilities that a claim is true. `review_research_report()` applies the rubric to every retrieved source for a claim; `make_model_source_reviewer()` adapts any configured EVA `.chat(messages)` client, including `RoutedModelClient`. Provider cost, locality, and external-data approval remain enforced by the existing router.

No arbitrary model-generated shell/Python execution or self-modifying code is implemented.

## Croatian model benchmark

A fixed Croatian evaluation set and one-shot runner are included:
- `benchmarks/croatian_eval.json` contains prompts and manual rubrics.
- `benchmark_model.py` records raw outputs, latency, host/runtime metadata, model/provider, and prompt-set SHA-256.
- It does not assign an automatic quality score; outputs must be manually scored.

The benchmark has not yet produced a model quality result. The user's local run correctly skipped it because the existing model was not already loaded or free RAM was below the conservative threshold. No model was installed or loaded for that run.

## Safety and cost policy

- Free-only by default. Paid and unknown-cost providers are excluded.
- Local inference is preferred.
- External inference is disabled unless explicitly allowed for the request; non-public data additionally requires explicit data-sharing approval.
- Routing never makes a paid call. The routed adapter sends a prompt only to a selected, explicitly configured provider when its `.chat()` method is invoked; external use remains opt-in and private-data sharing requires separate approval.
- Mutating, external, and system tools require explicit approval.
- Keep secrets, private memory, and production databases out of the public repository.

## Current verified state

- Local Python 3.14.10: 20/20 core tests passed after safe synchronization.
- Local Python 3.14.10: 38/38 combined core, planner, task journal, and benchmark tests passed in isolated staging.
- GitHub CI previously passed the same 38-test agent milestone across Python 3.10–3.13.
- Current branch passed 79 tests and CLI syntax checks on each of Python 3.10, 3.11, 3.12, 3.13, and 3.14 in GitHub Actions (commit `9a4d1939e584b25ed9a797c978893271b8b7e766`, run `51632888145`). The suite includes an end-to-end planner → supervisor approval gate → research adapter → durable task journal/evidence → claim-review test, alongside provider routing, source provenance, citation validation, DuckDuckGo parsing, and HTTPS/DNS safety checks. The end-to-end test uses fakes; no live public search was run. The local Windows Python 3.14.10 installation has not yet been used for a fresh run.
- Existing local SQLite database, Ollama installation, model files, and Windows activation automation were not changed.
- Isolated branch: `eva/project-4-independent-core-2026-12-23`; draft PR #1 remains unmerged. `main` is unchanged.

## Next milestones

1. Run a controlled, approved public research query through the built-in adapter; improve claim-level evidence comparison and source-quality scoring.
2. Benchmark the already-installed local model only when it is already loaded and memory headroom is adequate.
3. Add signed checkpoints and encrypted, versioned backups.
4. Prove cold-start recovery and migration to a clean second host.
5. Add service supervision and optional multi-host execution.
6. Only after software safety is proven, develop simulation-first perception, speech, and robotics with an independent safety controller and emergency stop.
