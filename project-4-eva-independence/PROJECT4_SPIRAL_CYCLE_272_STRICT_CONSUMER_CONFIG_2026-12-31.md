# Slobodna Eva — Spiral cycle 272: strictly parse local consumer configuration

## Finding

After cycles 269–271 hardened local activation state, remote receipts and both local GPT response-envelope readers, source review found that the consumer's local configuration was still loaded with permissive default `json.loads()`. Duplicate keys could silently override paths or polling settings, and non-standard `NaN` / `Infinity` constants were accepted in extension fields.

## Change

Route configuration loading through a small dedicated helper that reuses the existing duplicate-key and non-standard-constant rejection hooks. Require a JSON object and normalize malformed, unreadable or ambiguous configuration to `activation_config_invalid`. Preserve UTF-8 BOM compatibility. Add focused synthetic regressions for duplicate keys, all three non-standard constants, non-object roots and valid BOM-prefixed configuration.

## Scope and safety

Only the local consumer configuration reader and its focused tests change. No activation flow, Bridge dispatch, scheduler, Chrome/UIA automation, SQLite, Ollama, local runtime, permissions, credentials, paid services or new dependencies are changed. Tests use temporary files only.

## Verification

Exact-head GitHub Actions validation on Python 3.10–3.14 and Windows/PowerShell is required. Results will be recorded after completion.

Draft/unmerged; stacked directly on Project 4 Spiral cycle 271, not `main`. No merge to `main`.
