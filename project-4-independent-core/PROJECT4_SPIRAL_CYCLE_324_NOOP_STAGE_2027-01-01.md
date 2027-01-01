# Slobodna Eva — Spiral cycle 324: no-op receipt staging

## Finding

A successful `git add` followed by `git diff --cached --quiet -- <receipt>` can return status 0 when no staged receipt delta exists. Treating that status as safe and proceeding to push can silently publish no receipt when the local HEAD also lacks it.

## Change

Keep the existing status-1 path for a newly staged receipt. For status 0, verify that HEAD already contains byte-for-byte the exact receipt written for this event (the legitimate ambiguous-commit retry case). Otherwise fail closed with `activation_receipt_stage_failed`; do not commit or push.

Unexpected probe statuses continue to fail closed.

## Regression

A temporary local/bare repository simulates a successful `git add` wrapper that does not stage the receipt. The real diff probe returns 0. Verify no commit/push, unchanged HEAD and remote-tracking ref, and preservation of pre-existing staged, unstaged, untracked and stash state. Retry with real staging must commit and publish the receipt exactly once and restore unrelated local work exactly.

## Scope

One narrowly scoped consumer guard and its regression test. No live activation, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, stable local runtime, credentials, paid services or dependencies changed.

## Verification

Require exact-head compilation and the full consumer suite on Python 3.10–3.14 and Windows. Keep Draft/unmerged; never merge to main.
