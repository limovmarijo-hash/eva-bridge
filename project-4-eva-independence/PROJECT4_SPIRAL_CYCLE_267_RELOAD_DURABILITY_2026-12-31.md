# Slobodna Eva — Spiral cycle 267: verify response state after consumer restart

Cycle 266 proves the verified GPT response is written to the local state file and omitted from the public receipt. This follow-up closes the process-boundary gap: after the original consumer finishes, a newly constructed consumer must load the same state file through the production `_state()` reader and recover the exact response text, verified flag and matching SHA-256 digest.

The regression reuses the cycle-266 temporary relay and synthetic activation. It does not launch a real GPT activation or contact a remote service. It adds assertions to the existing persistence test rather than duplicating setup.

Verification: run the exact cycle-267 head on Python 3.10–3.14 and Windows/PowerShell; inspect the executed regression name and full suite results.

Test-only. No production code, Bridge dispatch, activation timing, scheduler, Chrome/UIA automation, SQLite, Ollama or local runtime changes. No credentials, paid services, new dependencies or archive downloads.

Draft/unmerged; stacked directly on Spiral cycle 266, not `main`. No merge to `main`.
