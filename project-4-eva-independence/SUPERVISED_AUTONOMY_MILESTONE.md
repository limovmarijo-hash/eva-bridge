# Slobodna EVA — supervised autonomy and provider routing

Updated: 2026-12-24

## Purpose

Project 4 builds Slobodna EVA as an independently hosted AI system, not a memory database or chatbot wrapper. EVA must own its identity, knowledge, planning, controlled action, recovery, replaceable model backends, and later distributed compute and safe physical embodiment.

## Implemented

- Model-proposed JSON task plans; planning never executes actions.
- Exact allowlisted tool names and argument validation; no generic shell/Python execution tool.
- Read-only tools execute under supervision; write, external, and system capabilities require explicit `ApprovalGrant`.
- Separate SQLite `TaskJournal` persists plans, step states, approval evidence, results, and audit events; tasks can be loaded and resumed after process restart.
- `provider_router.py` selects from configured inference providers using explicit capabilities, availability, verified cost, locality, and privacy permissions.
- Free-only mode rejects paid and unknown-cost providers. Local providers are preferred. External inference is opt-in; non-public data requires separate explicit data-sharing approval.
- Provider routing is advisory only and performs no network request or model load.

## Verified

- User's Windows Python 3.14.10 staging validation: 38/38 core, planner, task journal, and benchmark tests passed.
- GitHub CI run #64/#65 on commit `0512ee56afb2d6ceff9db45c510f456b85bc85cf`: all four Python 3.10–3.13 jobs passed for the 38-test milestone.
- New provider-router tests are awaiting CI.

## Limitations

This is a supervised autonomy foundation, not yet a continuously operating agent. Approval is still supplied by the supervising interface; durable approver identity/authentication and a user-facing approval UI are future work. Task audit events are durable but not yet cryptographically chained or signed. No model benchmark has been completed on the Lenovo because the existing model was not already loaded or memory headroom was insufficient; no model was loaded or installed for the test.

## Next priorities

1. Validate provider routing and add constrained research/search tools with source provenance and independent verification.
2. Benchmark the existing local model only when already loaded and memory headroom is adequate.
3. Add signed checkpoints and encrypted, versioned backups.
4. Prove cold-start recovery and migration to a clean second host.
5. Add service supervision and optional multi-host scheduling.
6. Design simulation-first perception, speech, and robotics with an independent safety controller, limits, and emergency stop.

## Safety rule

Model output is untrusted input. Planning is not authorization. Every tool is explicitly registered and schema-checked. Mutating, external, and system actions require a separate approval signal from the supervising application.
