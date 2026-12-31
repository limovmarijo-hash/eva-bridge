# Slobodna Eva — Spiral cycle 152: encoded dot and backslash URI boundaries

## Independent review finding

Cycle 151 closed the cross-runtime normalization gap for percent-encoded unreserved characters and dot-segment paths. Two adjacent normalization forms deserve explicit regression coverage: percent-encoded dot segments and backslashes in an HTTP(S) authority/path string, which URI implementations may reinterpret as path separators.

## Isolated test-only increment

- Add an encoded dot-segment case and require a noncanonical path classification.
- Add a backslash authority/path case and require that no conversation candidate is extracted.
- Keep the route classifier unchanged; it must continue to reject inputs whose untouched path cannot be reconciled with the normalized URI path.
- Execute the same behavior suite under PowerShell 7 and Windows PowerShell 5.1 through the existing workflow.

## Safety and scope

Pure candidate classification only. No UIA interaction, focus changes, clicks, typing, sends, navigation, window/tab changes, page/composer/response reads, raw URL output, or process launches. No stable Lenovo runtime, scheduler, Bridge, Chrome session, SQLite, Ollama, model, or installed files changed. No secrets, paid services, or new dependencies.

Draft/unmerged; stacked on Spiral cycle 151, not main. Exact-head PowerShell 7 and Windows PowerShell 5.1 tests required before claiming success.
