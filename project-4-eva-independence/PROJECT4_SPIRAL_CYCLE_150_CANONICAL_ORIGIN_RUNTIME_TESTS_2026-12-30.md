# Slobodna Eva — Spiral cycle 150: execute canonical-origin classification tests

## Independent finding

Cycle 149 added the canonical HTTPS origin guard, but its regression was a Python source-contract assertion. The Windows workflow parsed the PowerShell file without executing the route-classification logic. That left default-port, user-info, host, and path behavior untested at runtime.

## Isolated correction

- Extract the pure URI classification into `Eva-ChatRouteClassifier.ps1`.
- Keep the existing UIA probe read-only and call the helper only after reading the single omnibox ValuePattern.
- Add a dependency-free PowerShell behavior test covering canonical hosts, explicit default port, non-default port, embedded user-info, unapproved host, home route, malformed conversation path, and plain HTTP.
- Execute the same behavior tests under PowerShell 7 and Windows PowerShell 5.1 in CI.
- Preserve the existing candidate-only semantics: the helper classifies a URI but never authorizes a send or proves thread identity.

## Safety boundary

No focus changes, clicks, typing, sends, navigation, window/tab changes, page/composer/response content reads, raw URL output, or process launches. The helper is pure and receives only a URI value already obtained by the read-only probe.

No stable Lenovo runtime, scheduler, Bridge, Chrome session, SQLite, Ollama, model, or installed files changed. No secrets, paid services, new dependencies, or user content access.

Draft/unmerged; stacked on Spiral cycle 149, not main. Exact-head Python 3.10–3.14 and Windows PowerShell 5.1/7 CI required; no success claimed until complete.
