# Slobodna Eva — Spiral cycle 404: incomplete post-apply recovery-stash inventory

## Finding

Cycle 403 covers a successful post-create inventory response that omits the recovery stash before rebase/apply. The adjacent boundary occurs after the stash has been applied successfully: the follow-up inventory command succeeds but omits the still-existing stash. The current consumer silently skips the drop and proceeds with the recovery receipt push, treating an incomplete inventory as proof that cleanup is unnecessary.

## Change and regression

The consumer now fails closed when the post-apply inventory cannot confirm the exact recovery-stash identity. It preserves the restored work and recovery stash, and does not drop the stash or perform the final recovery push.

A synthetic local/bare repository injects the successful-but-incomplete inventory response after a real stash apply. The regression verifies the exact local receipt, unchanged remote ref, restored staged/unstaged/untracked work, recovery stash identity and contents, and both pre-existing stash identities.

## Scope and verification

One narrow production guard plus a deterministic regression, documentation, and dedicated CI. No live activation, stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, Project 2, credentials, paid services or new dependencies changed. CI compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. All six jobs must pass on the final head.

Draft/unmerged; stacked directly on Project 4 Spiral cycle 403 (#838). No merge to main.
