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
- `claim_evidence.py` independently classifies each retrieved source as supporting, contradicting, neutral, or insufficient for a claim. Directional classifications require exact quotations from that source. It identifies opposing evidence and visible shared dependencies (author, publisher, funder, upstream primary source, and domain); different domains are never treated as proof of independence. `assess_research_report()` combines this with per-source quality reviews while keeping quality and evidential direction separate.
- `autonomous_loop.py` adds bounded task chaining. After a task completes, `ModelObjectiveBacklog` asks the configured EVA model to select the next useful task from the mission and completed-task history; the normal planner then creates a fresh allowlisted plan. Completed-task metadata is persisted in the separate task journal and restored after restart. The loop stops on approval requirements, errors, repeated objectives, an empty backlog, or a configurable per-cycle limit. It never grants approval itself. `run_autonomous_mission()` is the reusable entrypoint. It now also accepts an optional `on_task_completed` callback that receives only compact task metadata (never raw tool results); callback failure is surfaced as `handoff_failed` and stops the chain rather than silently losing a development handoff. The Lenovo CLI now writes a deterministic, idempotent event to `~/.eva/project4-handoff-outbox` after each completed task. `development_handoff.py` rejects unexpected fields and common secret patterns, and the Local Bridge validates the event again before publishing it under `events/` on the configured private relay result branch (the stable default is `results`; isolated v0.4 staging uses `results-v2`). The bridge removes the local outbox file only after the relay push succeeds or the same event is already present remotely. This delivers the completion event to the private relay; it does not yet wake ChatGPT or control the browser.
- `autonomous_cli.py` is the local Lenovo runner. It uses the known local Ollama model `qwen2.5:0.5b`, verifies the model is present without loading it during preflight, restricts inference to loopback, and creates separate Project 4 memory/task databases (`~/.eva/project4-memory.sqlite3` and `~/.eva/project4-tasks.sqlite3`) without touching the legacy EVA database. External research and memory writes remain approval-gated. A pending step can be approved individually with `--approve-task-id`, `--approve-step` (zero-based), and `--approval-reason`; the runner resumes that task and then continues selecting the next one. If a cycle pauses, inspect the reported task/step, then rerun the same mission with `--approve-task-id TASK_ID --approve-step STEP_INDEX --approval-reason "..."` to approve only that one pending step, resume it, and continue the automatic cycle.
- `source_quality.py` adds claim-specific source reviews across authority, directness, methodology, currency, relevance, transparency, and balance. Each non-null rating must include an exact quotation found in the retrieved source; unknown dimensions reduce coverage and can force an `insufficient_data` result. Scores are weighted, explainable evidence appraisals—not probabilities that a claim is true. The current weights and score bands are transparent initial heuristics, not empirically calibrated thresholds; they require evaluation against the Croatian benchmark and expert-labelled examples before being treated as validated. `review_research_report()` applies the rubric to every retrieved source for a claim; `make_model_source_reviewer()` adapts any configured EVA `.chat(messages)` client, including `RoutedModelClient`. Provider cost, locality, and external-data approval remain enforced by the existing router.

No arbitrary model-generated shell/Python execution or self-modifying code is implemented. The local autonomous runner is a bounded foreground CLI, not an always-running Windows service; the command must be explicitly started and remain active during its cycle.


Run a bounded local autonomous cycle on the Lenovo (default model: `qwen2.5:0.5b`, local Ollama at `127.0.0.1:11434`):

```powershell
python autonomous_cli.py --mission "Continue developing Slobodna EVA: improve evidence quality, reliability, and safe autonomy." --max-tasks 10
```

The runner continues automatically after each completed task. It stops when the model declares the mission complete, the cycle limit is reached, or a task fails. At an external/write approval gate it saves the task and reports the exact pending step. After inspecting it, the user can approve that single step with the flags above; the CLI resumes the task and starts selecting the next one. It does not run as a background service; the command must remain active during the cycle.


## Reciprocal development loop

The intended GPT↔EVA development loop is specified in [RECIPROCAL_DEVELOPMENT_LOOP.md](RECIPROCAL_DEVELOPMENT_LOOP.md). The autonomous runner now exposes a tested completion-notification seam: after a task is durably recorded as completed, it can send a minimal metadata event to a caller-supplied handoff adapter. This is an integration point, not yet an automatic ChatGPT wake-up mechanism.

The current Local Bridge can execute only its fixed diagnostic/verification allowlist. The isolated Project 4 branch now includes a GPT activation consumer and PowerShell UI launcher that submit a constrained handoff prompt, wait for a unique response marker, and extract the assistant response through Windows UI Automation. The consumer publishes a `response_received` receipt with the response text and SHA-256 digest. The Local Bridge imports only matching, hash-verified receipts into `~/.eva/project4-gpt-response-inbox`; the next `autonomous_cli.py` run supplies those responses as advisory context to EVA's objective selector, then archives the consumed inbox files under `processed/`. No paid model API or continuous ChatGPT session is used. This bidirectional path is implemented in the branch but is not yet installed or verified on the Lenovo; a harmless full-cycle test is still required. Even after verification, this is event-triggered reactivation, not continuous thought.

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
- Latest full-code GitHub Actions run `51635971777`, commit `36596b2084b980602eb66659f30e45f0f0f4286f`: **110/110 tests passed on Python 3.10, 3.11, 3.12, 3.13, and 3.14**; `python -m py_compile *.py` also passed on all five versions. Tests cover claim/evidence conflicts, exact evidence quotes for dependency metadata, combined source-quality assessment, bounded task chaining, local Ollama preflight, loopback-only routing, and durable task-history recovery. CI uses test doubles; it did not invoke the real local Qwen model or perform live public research. The latest files have not yet been freshly tested on the user's Windows installation.
- Existing local SQLite database, Ollama installation, model files, and Windows activation automation were not changed.
- Isolated branch: `eva/project-4-independent-core-2026-12-23`; draft PR #1 remains unmerged. `main` is unchanged.

## Next milestones

1. Synchronize the verified Project 4 branch to the Lenovo, run the 110-test suite locally, and perform a controlled first autonomous cycle using the local Qwen model.
2. Run a controlled public research query after explicitly approving the research tool; evaluate the initial quality rubric against Croatian expert-labelled examples.
3. Benchmark the already-installed local model only when it is already loaded and memory headroom is adequate.
4. Add signed checkpoints and encrypted, versioned backups.
5. Prove cold-start recovery and migration to a clean second host.
6. Add service supervision and optional multi-host execution.


## EVA Local Bridge (initial implementation)

eva_local_bridge.py is a limited outbound-only bridge between ChatGPT and the Lenovo. It polls a separate **private** GitHub relay repository; no inbound network port is opened and no paid API is required.

Bridge v0.4.0 adds supervised capabilities alongside the original six fixed verification operations: UTF-8 file installation inside the Project 4 root (hash verification, path restrictions, backup and atomic replacement), PowerShell script execution (bounded script/time, full local approval prompt), and limited Windows desktop actions (active-window title, click, key allowlist, text entry). File writes, PowerShell scripts, and desktop mutations fail closed unless a local user approves the exact operation. PowerShell is not a sandbox and runs with the logged-in user's existing permissions. The extension does not update the installed LocalBridge agent, scheduled tasks, databases, or stable automation; a side-by-side staged upgrade remains necessary.

Install the original stable Bridge only when intentionally setting up a new machine. For this capability branch, run the standalone staging installer. It downloads the two agent source files from a pinned immutable commit and verifies their Git blob hashes; the whole development branch does not need to be checked out locally:

\`\`\`powershell
Set-ExecutionPolicy -Scope Process Bypass -Force
.\Install-EVA-Local-Bridge-Staging.ps1
\`\`\`

The installer requires Git, Python, and a Git credential helper already authenticated to GitHub. It uses that credential only in memory to query the GitHub API and verifies that the relay repository is private before creating staging files. It does not require GitHub CLI (`gh.exe`). The default relay is `limovmarijo-hash/eva-local-bridge`; the installer initializes isolated `requests-v2` and `results-v2` queues and registers a separate limited-user task. The ChatGPT GitHub connection must separately be granted access to that private repository before this conversation can submit tasks or read results. The ChatGPT GitHub connection must separately be granted access to that private repository before this conversation can submit tasks or read results.

Install the matching GPT consumer with `Install-EVA-GPT-Handoff-Staging.ps1 -RegisterScheduledTask -StartConsumer`. It uses `results-v2`, its own relay clone/state/lock, and a separate scheduled task; it does not replace the existing consumer or activation automation. Both staging installers verify immutable source blob hashes and fail closed on missing GitHub authentication or non-private relay configuration.

See LOCAL_BRIDGE_SECURITY.md and BRIDGE_TASK_PROTOCOL.md. Version 1 requests remain supported; version 2 is required for new capability operations.

## Local verification — 24 December 2026

The bridge was installed and exercised on the Lenovo. These are observed local results, not CI simulations:

- `health_check`: success; Python 3.14.10, Windows, Project 4, Ollama CLI, and PowerShell detected.
- `powershell_diagnostics`: success; Windows 10.0.19045.0, Windows PowerShell 5.1.19041.6456, 5.7 GB total RAM, approximately 1.0–1.1 GB free RAM, and 135.9 GB free on C:.
- `ollama_list`: success; the installed model `qwen2.5:0.5b` was listed.
- `ollama_running`: success; no Ollama model was loaded during the checks.
- `run_project_tests`: success; 29/29 tests passed in two separate local runs.
- `compile_project`: success; 50 Python files compiled in two separate local runs.
- A separate fixed PowerShell diagnostics task completed successfully in 0.942 seconds.

The local bridge therefore demonstrated the complete request → Lenovo execution → private relay result path for every version 0.1 allowlisted operation. The local test count (29) is distinct from the GitHub Actions matrix count (132) reported for PR #7. The local model was not loaded and no inference benchmark or autonomous model cycle was performed; available free RAM was about 1 GB. No source files, local databases, Ollama models, or pre-existing Windows automation tasks were changed by these diagnostic runs.

As of the 24 December local verification, the installed Lenovo agent was still the restricted v0.3.0 build. The v0.4.0 extension is isolated on a separate development branch and has passed GitHub CI, but it is not installed or locally exercised. The side-by-side installer is Install-EVA-Local-Bridge-Staging.ps1; it creates a separate staging directory, task, and relay queues (requests-v2 / results-v2) so the stable agent cannot consume or reject v2 tasks. This staging bootstrap must be run locally once because the installed v0.3.0 protocol cannot install or update its own agent.
