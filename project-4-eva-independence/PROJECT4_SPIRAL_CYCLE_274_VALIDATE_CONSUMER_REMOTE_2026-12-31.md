# Slobodna Eva — Spiral cycle 274: validate the configured Git remote

## Finding

Cycle 273 validates the consumer configuration fields, but a non-empty `remote` string was still passed directly to Git commands and interpolated into a remote-tracking ref. An option-like or malformed value could fail unpredictably or alter command interpretation.

## Change

Validate remote names before constructing refs or invoking Git. Accept a bounded, conservative Git remote-name character set; reject leading option characters, whitespace, path separators, dot-dot and trailing dots. Keep the existing default `origin` and support ordinary custom names.

## Verification

Focused regressions reject option-like, whitespace, path-like, dot-prefixed and trailing-dot names, and accept a safe custom remote. Exact-head CI must pass Python 3.10–3.14 and Windows/PowerShell validation.

## Safety and scope

Only consumer remote-name validation and tests change. No activation flow, Bridge dispatch, scheduler, Chrome/UIA automation, SQLite, Ollama, local runtime, credentials, paid services or dependencies are changed. No live activation is performed.

Draft/unmerged; stacked directly on Project 4 Spiral cycle 273 (#595), not `main`. No merge to `main`.
