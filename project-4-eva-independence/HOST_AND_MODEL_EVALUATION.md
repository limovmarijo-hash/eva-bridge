# Project 4 — host and model evaluation (2026-12-24)

## Working name and mission
Working name: **Slobodna Eva**.
Build a portable EVA system that can run outside ChatGPT, with its own model runtime, application logic, memory, project registry, task orchestration, and later a safe embodiment interface.

## Current deployment decision
The user does not want to provide a bank card or bank-account details for hosting. Oracle Cloud and other card-required hosting providers are therefore not part of the initial deployment plan.

The first execution host is the user's existing Lenovo 81V5 laptop:
- AMD Ryzen 5 3500U, 4 cores / 8 threads.
- Integrated Radeon Vega 8 graphics.
- Two reported 4 GB RAM modules (8 GB installed); Windows reported about 5.71 GiB usable physical memory.
- Windows 10 Home.
- This is a constrained development/orchestration host, not a large-model server.

Keep the core lightweight and portable. It must not require a local LLM to start. Any local model is optional and must be benchmarked on this hardware. The laptop must be powered on and connected for local orchestration to run.

## Distributed architecture
- **EVA Core on Lenovo:** identity/configuration, project registry, task planning, provider selection, permissions, audit trail, and lightweight scheduling.
- **Memory:** backend-independent MemoryBackend interface. Keep SQLite as the local transactional working store initially. Add encrypted, versioned exports to a private GitHub repository as an off-device backup/synchronization layer. GitHub is not a live SQL database. Never put private memory or secrets in a public repository.
- **Source code:** GitHub repository, Project 4 isolated on its own branch until reviewed.
- **AI models:** optional local model plus replaceable remote model adapters. ChatGPT/OpenAI is an optional external provider, not EVA's foundation.
- **Search/tools:** adapters for Google search where an authorized interface is available, alternative web search providers, and specialist tools. No single provider is mandatory.
- **Compute:** optional external compute for heavier work, selected only after verifying no-card access, privacy, free limits, and cost. No paid service without explicit approval.
- **Migration:** the same core, identity data, memory export, and project registry must be portable to another Windows/Linux host.

See ADR-001 for the accepted cardless deployment decision, memory safeguards, provider selection policy, autonomy boundaries, and acceptance tests.

## Model candidates — provisional only
Qwen3 0.6B, 1.7B, and 4B remain candidates for controlled benchmark testing, not selected production models. Published model-file size is not total runtime RAM. KV cache, context length, runtime overhead, OS, and concurrent services consume additional memory. The Lenovo's available memory makes even small models a measured experiment, not an assumption.

Model acceptance must test:
1. Croatian grammar and correct diacritics (č, ć, dž, đ, š, ž).
2. Faithful summarization of EVA project records without invented facts.
3. Retrieval-grounded answers and explicit uncertainty when memory lacks an answer.
4. Separation of Projects 1–4.
5. Safe tool-call planning without executing unapproved actions.
6. Stability, latency, throughput, peak RAM, and CPU load.
7. Reproducibility using fixed prompts, model digest, and runtime version.

Memory correctness must be tested separately from model fluency. A model passing language tests does not prove continuity, autonomy, or consciousness.

## Provider independence
For each task EVA should estimate its capability, select the least-cost suitable provider, minimize shared data, verify important results, record provenance, and fall back when a provider is unavailable. Paid API calls require explicit cost ceilings and must never be assumed free. Credentials stay in local environment variables or an OS credential store, never in Git.

## Current evidence
- The Project 4 branch contains the portable Python core, SQLite memory/event history, replaceable inference adapters, tests, and architecture documents.
- The prior host/model document reported a successful GitHub Actions run. That CI result validates only the code exercised by that workflow; it does not validate deployment, model quality, server availability, or continuous autonomy.
- The branch and open draft PR must be inspected again before claiming current CI status.
- No external host, remote memory backend, Google search API, or local model is claimed as provisioned or tested by this document.

## Next implementation sequence
1. Inspect the current Project 4 core and tests; identify whether the MemoryBackend boundary already exists or needs a small interface.
2. Add an encrypted export/import format and integrity/restore tests before connecting remote storage.
3. Implement a private-repository backup adapter only after encryption, credential handling, conflict behavior, and restore are tested.
4. Add provider registry/capability scoring and safe fallbacks for model/search adapters.
5. Run clean-host tests on the Lenovo; benchmark a small model only if memory headroom permits.
6. Prove cold-start recovery and migration to a second host.
7. Add supervised autonomous task execution after permission and audit tests pass.

## Explicit non-claims
No cloud account, VPS, remote database, API credential, local model, or continuous background service has been configured by this work. GitHub Actions passing does not prove the system can run continuously on the Lenovo or independently of ChatGPT.
