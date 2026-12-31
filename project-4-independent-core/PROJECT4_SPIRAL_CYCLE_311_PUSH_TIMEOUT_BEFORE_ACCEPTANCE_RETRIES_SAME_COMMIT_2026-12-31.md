# Slobodna Eva — Spiral cycle 311: retry after push timeout before remote acceptance

## Purpose

Cover the complementary ambiguous outcome where a push times out before the remote accepts it.

## Regression

A temporary local repository and bare Git remote are created. The first receipt push is intercepted before execution and raises `subprocess.TimeoutExpired`, leaving the receipt commit local but not published. The retry must:
- fetch the configured result branch and confirm the receipt is not yet remote;
- recognize that the receipt is already committed locally;
- avoid creating a second commit;
- push the existing receipt commit exactly once;
- preserve staged, unstaged and untracked unrelated local work and the stash list.

The bare remote must advance from one baseline commit to exactly two commits after retry, with one receipt.

## Scope and safety

Test-only. Uses temporary local/bare repositories and synthetic receipt data. No production behavior, live activation, Bridge dispatch, scheduler, Chrome/UIA, SQLite, Ollama, stable local runtime, credentials, paid services or dependencies changed.

## Verification

GitHub Actions run **53050132732** passed **6/6 jobs**: Python 3.10–3.14 and Windows. Python 3.10 and Windows logs show the new regression executed and passed; each suite reported **51 tests**. This report is part of the Draft PR branch only; do not merge to `main`.
