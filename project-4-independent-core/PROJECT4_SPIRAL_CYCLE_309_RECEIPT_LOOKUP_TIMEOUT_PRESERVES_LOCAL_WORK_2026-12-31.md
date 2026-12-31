# Slobodna Eva — Spiral cycle 309: receipt lookup timeout preserves local work

## Purpose

Add a separate failure-path regression for a timeout while inspecting the refreshed remote receipt tree.

## Regression

A temporary bare Git remote and relay repository are initialized. The relay receives staged, unstaged, and untracked local work. The initial configured-branch fetch is allowed to complete; the subsequent `git ls-tree` lookup is injected to raise `subprocess.TimeoutExpired`.

The test verifies that:
- fetch completes and receipt lookup is the next attempted Git command;
- the lookup timeout propagates rather than being treated as an empty receipt result;
- HEAD, index, worktree, untracked data, stash list, and remote-tracking ref remain unchanged;
- no local activation receipt file is created.

This is distinct from cycle 308, which covers timeout during the initial fetch, and cycle 307, which covers a nonzero fetch failure.

## Scope and safety

Test-only change. No production behavior, live activation, Bridge dispatch, scheduler, Chrome/UIA, SQLite, Ollama, stable local runtime, credentials, paid services, or dependencies changed. All Git operations use temporary local/bare repositories and synthetic receipt data.

## Verification

GitHub Actions run **53049784342** passed **6/6 jobs**: Python 3.10–3.14 and Windows. Python 3.10 and Windows logs show the new regression executed and passed; each suite reported **49 tests**. Keep this PR Draft and unmerged; do not merge to `main`.
