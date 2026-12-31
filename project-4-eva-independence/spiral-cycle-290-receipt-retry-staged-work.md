# Slobodna Eva — Spiral cycle 290: preserve staged work during receipt push recovery

## Discovery

Cycle 289 proves that the path-limited receipt commit leaves staged edits, additions, and deletions out of the published receipt. A separate failure path remained: if another writer advances the remote branch between refresh and receipt push, the retry's `git pull --rebase` fails while those unrelated staged changes remain in the index.

## Smallest change

On push rejection, snapshot the complete local worktree/index (including untracked files) into a uniquely labeled stash, rebase the receipt commit onto the refreshed remote branch, restore the stash with `--index`, remove only the stash created for this retry, and retry the push. If recovery fails, the stash remains available rather than discarding user work.

## Regression

Use a real temporary local repository, bare remote, and concurrent peer clone. Advance the remote after the relay's initial fetch; stage a tracked modification, tracked deletion, and unrelated addition; also retain an unstaged edit and an untracked file. Publish a synthetic receipt and verify:
- the concurrent remote commit and receipt are both present remotely;
- no unrelated local work is published;
- staged additions/modifications/deletions remain staged;
- unstaged and untracked work remain local;
- no temporary stash is left behind after successful recovery.

## Spiral verification and safety

Discover → reproduce → smallest isolated recovery change → exact-head full tests and compilation on Python 3.10–3.14 plus Windows.

Temporary repositories and synthetic receipts only. No live activation, Bridge dispatch, scheduler, Chrome/UIA, SQLite, Ollama, stable local runtime, credentials, paid services, or dependencies changed. Draft/unmerged; stacked on Spiral cycle 289 (#625), not main.
