# Slobodna Eva — Spiral cycle 273: validate consumer configuration fields

## Finding

Cycle 272 made configuration JSON parsing strict, but a syntactically valid JSON object could still omit required path settings or provide values of incompatible types. Such inputs could fail later during path construction or polling, after startup had already begun.

## Change

Validate the four required path settings (relay_repo, state_file, prompt_file, activation_script) as non-empty strings. Validate optional log_file and lock_file path settings, optional remote and result_branch strings, and poll_seconds as an integer or an integer-form string. Preserve existing defaults, numeric-string compatibility, and the existing 15–300 second runtime clamp. Unknown extension fields remain permitted.

Add focused tests for missing required settings, blank and incorrectly typed paths, invalid optional fields, booleans/floats/non-numeric polling values, and valid optional fields with numeric-string polling.

## Safety and scope

Only the local consumer configuration loader and its tests change. No activation flow, Bridge dispatch, scheduler, Chrome/UIA automation, SQLite, Ollama, local runtime, permissions, credentials, paid services or dependencies are changed. Tests use temporary files only. No live activation is performed.

## Verification

Run the repository's exact-head Project 4 validation on Python 3.10–3.14 and PowerShell syntax checks. Record only observed results.

Draft/unmerged; stacked directly on Project 4 Spiral cycle 272, not main. No merge to main.
