# Slobodna EVA — supervised autonomy milestone

Updated: 2026-12-24

## Purpose

Project 4 builds Slobodna EVA as an independently hosted AI system, not a memory database or a chatbot wrapper. EVA must own its identity, knowledge, planning, controlled action, recovery, replaceable model backends, and later distributed compute and safe physical embodiment.

The initial model is a replaceable open-model component. ChatGPT/GPT is not a required foundation.

## Implemented

`eva_agent.py` now provides:

- Model-proposed JSON task plans; planning never executes actions.
- Exact allowlisted tool names and argument validation.
- No generic shell, Python, or arbitrary-code execution tool.
- Read-only tools can execute under supervision.
- Write, external, and system capabilities always require an explicit `ApprovalGrant`.
- A separate SQLite `TaskJournal` persists task objectives, plans, step states, approval evidence, results, and audit events.
- Tasks can be loaded after process restart and resumed from the first unfinished step.
- Memory recall is read-only; memory writes are approval-gated.
- Errors stop the affected plan and are recorded in the task journal.

The task journal is separate from the existing EVA memory database. It does not alter the user's live memory store.

## Verified

- GitHub Actions run #59 for commit `61b4c2681c09f2d8b5b1d144041cfc9c4466b5b5`: all four Python matrix jobs (3.10, 3.11, 3.12, 3.13) passed.
- The Python 3.12 job log records 38 passing tests.
- The preceding run on the intermediate commit failed because a test still used the old approval argument. The test was corrected to use the explicit `ApprovalGrant` object; the subsequent full run passed.
- The user's local Python 3.14.10 has passed the 20 core tests, but the new planner/journal tests have not yet been run locally.

## Current limitations

This is a supervised autonomy foundation, not yet a continuously operating autonomous agent. Approval is represented as an object supplied by the supervising interface; a real user-facing approval UI and durable identity/authentication for approvers are still needed. Task journal audit events are durable but not yet cryptographically chained or signed. There is no always-on service, unconstrained internet access, self-modifying code, remote host, distributed scheduler, or robot control.

## Next priorities

1. Integrate provider capability/cost/privacy scoring and safe free-first fallbacks.
2. Add constrained research/search tools with source provenance and independent verification.
3. Benchmark the already-installed local model on the Lenovo using the fixed Croatian evaluation set; do not install larger models until memory headroom is measured.
4. Add signed checkpoints and encrypted, versioned backups.
5. Prove cold-start recovery and migration to a clean second host.
6. Add service supervision and only then optional multi-host scheduling.
7. Design simulation-first perception, speech, and robotics with independent safety controller, limits, and emergency stop.

## Safety rule

Model output is untrusted input. Planning is not authorization. Every tool is explicitly registered and schema-checked. Mutating, external, and system actions require a separate approval signal from the supervising application.
