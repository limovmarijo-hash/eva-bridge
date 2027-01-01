# Slobodna Eva — Spiral cycle 153: repair backslash URI regression fixture

## Independent review finding

Cycle 152's new backslash case failed before reaching the route classifier: the test cast a malformed authority/path string directly to System.Uri, and .NET rejected it as an invalid URI. This was a test-harness construction error, not evidence that the classifier accepted an unsafe route.

## Isolated correction

- Keep the backslash inside an otherwise parseable HTTPS path.
- Preserve the assertion that URI normalization must classify the original noncanonical path as `noncanonical_chatgpt_path` and produce no thread candidate.
- Do not change the production classifier or any UI interaction.

## Safety and scope

Pure test-only correction. No UIA interaction, focus changes, clicks, typing, sends, navigation, window/tab changes, page/composer/response reads, raw URL output, or process launches. No stable Lenovo runtime, scheduler, Bridge, Chrome session, SQLite, Ollama, model, or installed files changed. No secrets, paid services, or new dependencies.

Draft/unmerged; stacked on Spiral cycle 152, not main. Exact-head PowerShell 7 and Windows PowerShell 5.1 tests required before claiming success.