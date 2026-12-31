# Slobodna Eva — Spiral cycle 261: strict GPT response envelope parsing

The existing GPT activation consumer validates correlation IDs and thread IDs, but Python's default JSON decoder silently accepts duplicate object keys and keeps the last value. The response-envelope path also compared `schema_version` with integer 1 without checking its exact type; in Python, `True == 1`.

This cycle closes both ambiguities at the local response-file trust boundary:

- Reject duplicate JSON keys at every object depth in both normal response parsing and recovery after a launcher error.
- Require `schema_version` to be an actual integer equal to 1; booleans are rejected.
- Add regressions proving a boolean schema version and a duplicate correlation key cannot become a verified response. They remain `submitted_attempted`, with no accepted response text.

The change does not alter UI automation, activation timing, thread selection, message sending, Bridge dispatch, scheduler, SQLite, Ollama, or the user's local installation. It only makes response evidence fail closed when its JSON representation is ambiguous.

No live Bridge task is submitted. No new dependencies, secrets, or paid services. Draft/unmerged; stacked on Spiral cycle 260, not `main`. Exact-head Python 3.10–3.14 and Windows CI required.


## Verified validation

Exact-head GitHub Actions run `52957458350` passed all five Python versions (3.10–3.14) and the Windows PowerShell validation job (6/6 checks). The Python 3.10 log confirms `542 tests` ran successfully, including the new boolean-schema-version and duplicate-correlation-key regressions. The change remains Draft/unmerged and has not been installed on the local EVA runtime.
