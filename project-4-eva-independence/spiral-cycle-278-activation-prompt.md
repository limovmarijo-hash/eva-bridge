# Slobodna Eva — Spiral cycle 278: refresh the activation handoff prompt

## Finding

The local activation consumer still embeds an obsolete development instruction naming the retired branch `eva/local-bridge-2026-12-24` and a historical pull request `#7`. A newly activated ChatGPT conversation could therefore begin by inspecting stale context instead of discovering the current Project 4 state.

## Change

Replace those hard-coded historical references with an evidence-first instruction to inspect the repository's current state, active development branches, current Project 4 documentation, and latest Project 4 pull requests. Explicitly prohibit assumptions about branch names, PR numbers, or statuses. Preserve the existing safety constraints and correlated response markers.

Add regression assertions that the prompt requests current-state verification and contains neither stale reference. Make the logging test close and detach only its own file handlers so temporary-directory cleanup is reliable on Windows without shutting down process-wide logging.

## Verification

Exact-head Project 4 CI runs the consumer unit suite on Python 3.10–3.14 and Windows/PowerShell. The portable-core workflow also validates the full Project 4 test suite and PowerShell scripts.

## Safety and scope

Only the activation prompt text, its focused prompt test, this cycle note, and the exact-head workflow change. No activation execution, Bridge dispatch, scheduler, Chrome/UIA automation, SQLite, Ollama, stable local runtime, credentials, paid services, or dependencies are changed. Tests use temporary paths and mocked activation.

Draft/unmerged; stacked directly on Project 4 Spiral cycle 277 (#602), not `main`. No merge to `main`.
