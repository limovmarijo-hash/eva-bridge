# Slobodna Eva — Spiral cycle 407: restore unrelated stash identities after concurrent drop

## Finding

Cycle 406 detects when a stale numeric `stash@{n}` selector removes a pre-existing stash after an interleaved writer has already changed `refs/stash`. Detection alone leaves the unrelated stash commit absent from the stash inventory, even though its Git object can still be recovered by its immutable commit SHA.

## Change and regression

The recovery path now records each post-apply stash SHA together with its subject. If the post-drop inventory differs, it identifies expected stash identities that disappeared and attempts to reinsert them with `git stash store` using their original commit SHA and subject, in reverse order to reconstruct the expected ordering. It then independently re-reads and compares the complete ordered inventory. Any detected concurrent mutation still fails closed with `activation_receipt_stash_failed`; no final recovery receipt push occurs.

The synthetic local/bare repository regression interleaves a second drop after the recovery selector is resolved. It verifies that the unrelated stash SHA and payload are restored, the recovery stash is absent, the original staged/unstaged/untracked work is unchanged, the exact local receipt remains, and the remote ref is unchanged.

## Scope and verification

One narrow recovery repair plus deterministic regression, documentation and dedicated exact-head CI. No live activation, stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, Project 2 behavior, credentials, paid services or new dependencies changed. Dedicated CI compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14.

Draft/unmerged; stacked directly on Project 4 Spiral cycle 406 (#842). No merge to main. Do not mark verified until all six exact-head CI jobs pass.


## Cycle 408 ordering guard

A follow-up adversarial check confirms that `git stash store` always inserts at the top of the stash list. Reverse-order reinsertion is safe only when every missing identity is a prefix of the expected remaining inventory. The consumer now refuses to attempt a repair for a missing middle or suffix entry, avoiding a second mutation that would reorder unrelated user stashes. The existing cycle-407 prefix-restoration regression remains in place; focused helper tests cover both safe and unsafe positions. The operation still fails closed and never publishes a final receipt after concurrent inventory mutation.
