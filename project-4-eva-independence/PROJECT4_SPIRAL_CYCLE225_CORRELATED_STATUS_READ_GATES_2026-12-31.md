# Slobodna Eva — Spiral cycle 225: fail-closed correlated status reads

## Finding

Cycle 224 proves that an explicit status query reads only the task path on the configured staging request branch and then the matching result path on the configured staging result branch. The remaining boundary is whether the result lookup is blocked when the task ID is invalid, the request is absent, or the stored request cannot be validated.

## Isolated regression

The relay contract tests now record every read and prove:
- an invalid task ID causes no relay read;
- a missing request reads only its exact staging request path and fails before touching the result branch;
- a malformed stored request likewise blocks the result-branch read.

These tests pin the fail-closed ordering at the operation boundary, not merely the successful path.

## Verification boundary

Test-only increment. No relay production code, ActivationConsumer wiring, local Bridge task, UIA/Chrome interaction, focus, typing, Enter, navigation, message send, stable Lenovo/Windows runtime, scheduler, Chrome session, SQLite, Ollama or installed file changed. thread_identity_verified = false, send_authorized = false, message_sent = false, and read_only = true remain unchanged. No local execution or delivery is claimed. Free-only; no secrets, paid services or new dependencies. Draft/unmerged; stacked on Spiral cycle 224, not main. Exact-head Python 3.10–3.14 and Windows CI required.
