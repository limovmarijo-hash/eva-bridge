# Slobodna Eva — Spiral cycle 277: reject the reserved bare @ result branch

## Finding

Cycle 276 rejects malformed result-branch components, including empty components, dot-prefixed or dot-suffixed components, `.lock` suffixes, and the `@{` sequence. A final Git ref-format edge remains: the complete branch name `@` is reserved and cannot be used as a branch ref, but it passes the conservative character and component checks.

## Change

Reject the exact bare `@` result-branch name before constructing `refs/remotes/<remote>/<branch>`. Preserve valid nested branch names and all existing validation behavior. Add a focused constructor-only regression.

## Verification

Exact-head Project 4 CI runs consumer tests on Python 3.10–3.14 and Windows. Tests construct consumers against temporary paths and do not invoke Git, activation, network operations, or the local runtime.

## Safety and scope

Only result-branch validation, its focused test, the workflow, and this cycle note change. No activation flow, Bridge dispatch, scheduler, Chrome/UIA automation, SQLite, Ollama, stable local runtime, credentials, paid services, or dependencies are changed.

Draft/unmerged; stacked directly on Project 4 Spiral cycle 276 (#600), not `main`. No merge to `main`.
