# Project 4 — Spiral cycle 325: verify committed receipt before push

## Finding
Cycle 324 rejected a successful `git add` that staged no receipt delta. A separate ambiguous-success boundary remained: a commit command could return success without HEAD containing the receipt. The consumer would otherwise continue to push the previous HEAD and could return without publishing the receipt.

## Change
After either the staged-delta commit path or the legitimate already-committed retry path, read `HEAD:activations/<event_id>.json` and compare its exact bytes with the intended receipt. If the object is missing or differs, raise `activation_receipt_commit_failed` and do not push.

## Regression
A temporary local/bare repository test injects a successful no-op commit command. It verifies no push occurs, HEAD and the remote-tracking ref remain unchanged, and the receipt remains staged. A normal retry must then publish the exact receipt with exactly one push and one receipt commit.

## Scope and safety
No live activation, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, stable local runtime, credentials, paid services or dependencies are changed. Tests use temporary repositories only. Historical/PAPER constraints are unaffected. Draft/unmerged; stacked on Project 4 cycle 324 (#690), not main. No merge to main.

Exact-head CI is required on Python 3.10–3.14 and Windows.
