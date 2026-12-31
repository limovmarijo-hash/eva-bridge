# Slobodna Eva — Spiral cycle 310: idempotent retry after an accepted push timeout

## Purpose

Cover the ambiguous network outcome where the remote accepts a receipt push but the caller observes a timeout before receiving confirmation.

## Regression

A temporary local repository and bare Git remote are created. The test prepares staged, unstaged and untracked unrelated local work, then calls `_publish_receipt`.

The injected wrapper executes the real local `git push` successfully and raises `subprocess.TimeoutExpired` immediately afterward. A second call to `_publish_receipt` must:
- fetch the configured result branch;
- discover and validate the already-published receipt;
- return idempotently without creating another commit or issuing another push;
- preserve all unrelated staged, unstaged and untracked work and the stash list.

The bare remote must contain exactly the baseline commit and one receipt commit.

## Scope and safety

Test-only. Uses temporary local/bare repositories and synthetic receipt data. No production behavior, live activation, Bridge dispatch, scheduler, Chrome/UIA, SQLite, Ollama, stable local runtime, credentials, paid services or dependencies changed.

## Verification

GitHub Actions run **53049666023** passed **6/6 jobs**: Python 3.10–3.14 and Windows. Python 3.10 and Windows logs show the new regression executed and passed; each suite reported **50 tests**. Keep this PR Draft and unmerged; do not merge to `main`.
