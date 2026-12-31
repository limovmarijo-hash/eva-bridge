# Slobodna Eva — Spiral cycle 275: reject Git remote names with ref-forbidden suffixes

## Finding

Cycle 274 constrained configured remote names to a conservative character set and rejected path-like values, consecutive dots, and trailing dots. A remaining Git ref rule was not represented: a ref component ending in the literal suffix `.lock` is invalid. The remote name is embedded as a component in `refs/remotes/<remote>/<branch>`, so a value such as `origin.lock` passed the consumer's preflight but could not form a valid remote-tracking ref.

## Change

Reject configured remote names ending in `.lock` before assigning the value or constructing remote-tracking refs. Preserve the existing safe custom-name behavior. Add a focused regression for `origin.lock`.

## Verification

Exact-head Project 4 portable-core CI is required on Python 3.10–3.14 and Windows/PowerShell. The regression is constructor-only and uses temporary paths; no Git command, activation, network operation, or local runtime is invoked.

## Safety and scope

Only consumer remote-name validation, its focused test, and this cycle record change. No activation flow, Bridge dispatch, scheduler, Chrome/UIA automation, SQLite, Ollama, stable local runtime, credentials, paid services or dependencies are changed. No live activation is performed.

Draft/unmerged; stacked directly on Project 4 Spiral cycle 274 (#597), not `main`. No merge to `main`.
