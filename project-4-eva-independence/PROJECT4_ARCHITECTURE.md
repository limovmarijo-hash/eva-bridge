# Project 4 architecture — independent EVA

## Target architecture

    User / future robot sensors
              |
    Interface layer (CLI, API, speech, robot bridge)
              |
    EVA orchestration core
      identity/config | task planner | permissions | audit
      durable memory  | retrieval   | event history
              |
    Model adapter interface
      local model | compatible remote inference
              |
    Host runtime (PC / VPS / dedicated server)
              |
    Optional hardware adapters (camera, microphone, motors; safety-gated)

## Boundaries
- EVA application identity: versioned operating constitution, project definitions, preferences, and provenance-aware memory. These are portable data, not model weights.
- Inference engine: replaceable component. A model is not the whole agent; prompts, memory, orchestration, tools, and interfaces are separate.
- Execution host: GitHub stores source and history but does not keep a Python process alive. A PC, VPS, or other compute host is required.
- Embodiment: later hardware integration needs a narrow command API, simulation first, emergency stop, motion limits, and an independent safety controller.

## Validation gates
1. Portability: clean clone + supported Python + no ChatGPT dependency.
2. Persistence: restart process; verify memories and conversations remain.
3. Backend independence: switch model endpoint without changing memory schema.
4. Failure handling: offline endpoint, malformed response, timeout, empty memory, and database integrity tests.
5. Security: credentials only in environment/secret manager; no model-generated shell execution; allowlisted tools and audit log before actions.
6. Operational autonomy: supervised service, restart policy, health checks, logs, backups, and human override.
7. Embodiment: simulated sensors/actuators before physical hardware; safety controller independent of language model.

## Current blockers / decisions
- No user-controlled compute host has been provisioned or connected in this work session.
- Hardware, budget, power/network availability, and preferred deployment location are not specified.
- No model has been selected or benchmarked against actual hardware.
- The prototype has not been executed in a real Python runtime in this GitHub-only session; tests are not claimed as passed.
- API credentials must never be embedded in the repository.

## Next technical sequence
A. Run tests on a clean machine and add CI on this Project 4 branch only.
B. Benchmark candidate open-weight models against available hardware: license, RAM/VRAM, latency, Croatian quality, context length, tool reliability.
C. Implement signed/versioned memory export/import and a hash-chained append-only event ledger.
D. Add permissioned tools and a task supervisor with explicit approval boundaries.
E. Deploy to a controlled host and prove cold-start recovery without ChatGPT.
