# Slobodna Eva — Spiral cycle 308: receipt fetch timeout preserves local work

## Purpose

Add a failure-path regression for a timeout while refreshing the configured remote-tracking ref before activation receipt publication.

## Regression

A temporary bare Git remote and relay repository are initialized. The relay then receives staged, unstaged, and untracked local work. The test injects `subprocess.TimeoutExpired` into the initial `git fetch` invocation in `_publish_receipt`.

The test verifies that:
- the timed-out fetch is the only attempted Git command;
- the timeout propagates rather than being treated as a successful refresh;
- HEAD, index, worktree, untracked data, stash list, and remote-tracking ref remain unchanged;
- no activation receipt file is created locally.

This complements cycle 307, which covers a nonzero/failing fetch path. It covers the distinct timeout exception raised by `subprocess.run`.

## Scope and safety

Test-only change. No production behavior, live activation, Bridge dispatch, scheduler, Chrome/UIA, SQLite, Ollama, stable local runtime, credentials, paid services, or dependencies changed. All Git operations in the regression use temporary local/bare repositories and synthetic receipt data.

## Verification

The exact branch head must pass Python 3.10–3.14 compilation and the complete consumer unit suite, plus the Windows consumer suite. Do not merge this draft into `main` without the established review and integration process.
