# Slobodna Eva — Spiral cycle 276: validate Git result branch components

## Finding

Cycle 275 rejected remote names ending in `.lock`, but the configured result branch is also interpolated into a Git remote-tracking ref. The existing conservative character check still accepted invalid ref components, including empty components from repeated slashes, dot-prefixed or dot-suffixed components, `.lock` suffixes, and the special `@{` sequence.

## Change

Validate each slash-separated result-branch component before constructing `refs/remotes/<remote>/<branch>`. Reject empty components, components beginning or ending with a dot, components ending in `.lock`, and the `@{` sequence. Preserve ordinary nested branch names.

## Verification

Exact-head Project 4 CI runs consumer tests on Python 3.10–3.14 and Windows. Tests construct consumers against temporary paths and do not invoke Git, activation, network operations, or the local runtime.

## Safety and scope

Only result-branch validation, focused tests, the workflow, and this cycle note change. No activation flow, Bridge dispatch, scheduler, Chrome/UIA automation, SQLite, Ollama, stable local runtime, credentials, paid services, or dependencies are changed.

Draft/unmerged; stacked directly on Project 4 Spiral cycle 275 (#598), not `main`. No merge to `main`.
