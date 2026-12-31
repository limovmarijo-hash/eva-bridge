# Project 4 architecture — Slobodna EVA

## Mission

Build an independent AI system that can exist and operate outside ChatGPT/GPT. EVA owns its identity, operating constitution, project registry, knowledge/memory, planning, permissions, execution supervision, audit, recovery, and provider selection. It begins with replaceable open-weight models; the architecture must not confuse a model with the whole agent and must leave room for a future independently developed foundation model.

## Target architecture

    User / future robot sensors
              |
    Interface layer (CLI, API, speech, robot bridge)
              |
    EVA orchestration core
      identity/config | project registry | task planner
      permissions     | supervisor      | audit/event journal
      durable memory  | retrieval       | provenance
              |
    Capability/provider router
      local model | free compatible inference | search | specialist tools
              |
    Host runtime (Lenovo PC -> portable server -> optional worker pool)
              |
    Optional hardware adapters (camera, microphone, motors; safety-gated)

## Independence and portability boundaries

- EVA application identity: versioned operating constitution, project definitions, preferences, knowledge, and provenance-aware memory. These are portable data, not model weights.
- Project transfer: available knowledge and continuity records from Projects 1–3 may be imported as contextual knowledge, while their objectives, code, permissions, and execution remain separate.
- Inference engine: replaceable component. ChatGPT/OpenAI and other external models are optional tools, not EVA's foundation. Begin with free/open models and keep the system operable without a paid provider.
- Execution host: initial host is the Lenovo 81V5 (Ryzen 5 3500U, 8 GB RAM, Vega 8, Windows 10 Home). Keep orchestration lightweight and benchmark local models before selection.
- Hosting: free-only; do not assume card-required cloud accounts or paid compute.
- Source code: GitHub stores source and history but does not keep a Python process alive. Work remains on the isolated Project 4 branch; PR #1 stays draft and unmerged.
- Distributed execution: design portable task envelopes and backend-independent memory so later workers can be added without making one host or vendor mandatory.
- Embodiment: hardware integration comes later through a narrow command API, simulation first, emergency stop, motion limits, and an independent safety controller.

## Safety and execution model

1. The model proposes structured plans; a proposal is not authorization.
2. Only explicitly registered tools may execute.
3. Tool arguments are schema-checked; arbitrary shell/Python execution from model output is prohibited.
4. Read-only operations may run under supervision. Write, external, and system actions require explicit approval.
5. Results carry provenance and are independently verified when important.
6. Errors stop the affected plan; task state must eventually survive restart.
7. Secrets remain in environment variables or an OS credential store, never in Git.

## Current implementation

- Portable Python core with SQLite memory and conversation history.
- Replaceable Ollama and OpenAI-compatible inference adapters.
- Hash-chained memory/message event ledger; strict integrity checks and transactional export/import.
- Supervised planner/tool registry in `eva_agent.py`, with durable SQLite task/step journal, restart/resume, and explicit approval boundaries.
- `autonomous_loop.py` supports bounded automatic continuation: a model-driven objective backlog selects the next task after completion; every task is replanned through the allowlisted planner. Completed-task metadata is restored from the durable task journal. Approval-required and failed tasks stop the cycle.
- `autonomous_cli.py` is the foreground Lenovo runner using the configured loopback Ollama model `qwen2.5:0.5b`. It keeps model traffic local and uses separate Project 4 memory/task databases; external research and memory writes remain approval-gated. It is not a background Windows service.
- `claim_evidence.py` classifies each source's relationship to a claim using exact quotations, flags conflicting evidence, and records visible author/publisher/funder/upstream-source dependencies. The combined assessment keeps source quality separate from evidence direction and from truth.
- Fixed Croatian evaluation set and benchmark runner exist; no model has yet been selected based on measured Lenovo performance.

## Validation gates

1. Portability: clean clone + supported Python + no ChatGPT dependency.
2. Persistence: restart process; verify memories, conversations, plans, and task state remain.
3. Backend independence: switch model endpoint without changing memory schema.
4. Failure handling: offline endpoint, malformed response, timeout, empty memory, task interruption, database integrity and recovery tests.
5. Security: credentials only in environment/secret manager; no model-generated shell execution; allowlisted tools and audited approvals.
6. Operational autonomy: supervised service, restart policy, health checks, logs, encrypted backups, human override; prove bounded task chaining and restart/resume at the host-entrypoint level. The foreground CLI exists; always-on service supervision remains future work.
7. Distribution: migrate state to a clean host and resume a task; add workers only after single-host recovery is proven.
8. Embodiment: simulated sensors/actuators before physical hardware; independent safety controller.

## Next technical sequence

A. Confirm CI and local compatibility of the supervised planner/tool registry.
B. Persist task plans, step state, approval decisions, and audit events; prove restart/resume.
C. Add free-first provider capability/cost/privacy routing and constrained search with provenance.
D. Benchmark candidate open models on the Lenovo and select only from actual measurements.
E. Implement encrypted, versioned backups and clean-host migration.
F. Deploy supervised runtime and optional distributed workers.
G. Develop simulation-first perception, speech, and robotics interfaces.
