# Slobodna Eva — Spiral cycle 154: explicit untrusted thread-candidate state

## Finding

The read-only UIA probe returned a URL-derived `thread_id_candidate`, while the source contract only implied that it was untrusted by checking the absence of authorization fields. A downstream reader could misinterpret the candidate as verified identity.

## Isolated correction

- Bump the probe output schema to version 2.
- Emit explicit `thread_id_candidate_is_trusted = false`, `thread_identity_verified = false`, and `send_authorized = false` fields.
- Strengthen the static source-contract test to require all three false values.
- Keep the candidate as diagnostic metadata only.

## Safety and scope

The probe remains read-only. No UIA focus, click, typing, send, navigation, window/tab change, page/composer/response content read, raw URL output, or process launch is added. No stable Lenovo runtime, scheduler, Bridge, Chrome session, SQLite, Ollama, model, or installed files changed. No secrets, paid services, or new dependencies. Draft/unmerged, stacked on Spiral cycle 153, not main.

Exact-head Python 3.10–3.14 and Windows/PowerShell 5.1/7 CI required. CI does not establish live Lenovo UIA identity or end-to-end activation.
