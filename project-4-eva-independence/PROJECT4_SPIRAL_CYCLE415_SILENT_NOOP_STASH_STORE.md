# Slobodna Eva — Spiral cycle 415: silent no-op stash-store outcome

## Finding

Cycles 409–414 cover stash-store success, ambiguous exceptions before/after side effects, inventory-read failure, and malformed inventory output. One adjacent outcome remains: the command wrapper reports success, but the requested stash is not inserted. A zero exit status alone must not be treated as proof that the stash identity was restored.

## Regression contract

A deterministic local Git repository starts with two ordered stashes. The newest prefix entry is dropped. The mocked stash-store boundary returns normally without performing the side effect; the subsequent inventory read returns the actual, still-incomplete stash list.

The helper must:
1. issue exactly one store command;
2. perform exactly one complete inventory reconciliation;
3. detect that the expected ordered inventory was not restored;
4. fail closed with `activation_receipt_stash_failed`; and
5. leave the independently observed actual stash inventory unchanged.

The test checks the actual stash inventory outside the mocked command boundary.

## Verification

Dedicated exact-head CI compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. Do not mark verified until all six jobs pass on the final head.

## Scope and safety

Regression test, documentation and dedicated exact-head CI only. No production recovery code, live activation, stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, Project 2 behavior, credentials, paid services or new dependencies changed.

Draft/unmerged; stacked directly on Project 4 Spiral cycle 414 (#855). No merge to main.
