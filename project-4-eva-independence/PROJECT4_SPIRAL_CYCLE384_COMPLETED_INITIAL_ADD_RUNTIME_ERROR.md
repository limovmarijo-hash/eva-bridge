# Slobodna Eva — Spiral cycle 384: completed initial receipt-add RuntimeError

## Finding

Cycle 383 normalizes a nonzero Git result (RuntimeError) at the initial receipt-only git add -- <receipt> boundary. Its regression covers rejection before the add side effect. Cycle 379 covers an add that completes before a timeout is reported, but the ambiguous completed-operation case must also be exercised with the newly normalized RuntimeError type.

## Regression

A synthetic local/bare repository performs the real initial receipt add and then injects RuntimeError, simulating the shared command wrapper reporting failure after Git has already staged the receipt.

The test verifies:
- the stable BridgeError("activation_receipt_stage_failed") contract;
- exact receipt bytes are present in the index while local HEAD and the remote ref remain unchanged;
- unrelated staged, unstaged and untracked work and two pre-existing stash identities remain unchanged;
- retry stages/checks the exact receipt, creates one receipt-only commit and publishes it once;
- retry does not repeat commit, consume stashes, or alter unrelated work.

## Verification gate

The exact-head workflow compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. All six jobs and the cycle-384 regression must pass before this cycle is verified.

## Scope and safety

Test-only; no production source change, live activation, stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, credentials, paid services or new dependencies. Draft/unmerged; stacked directly on Project 4 Spiral cycle 383 (#799). No merge to main.
