# Slobodna Eva — Spiral cycle 414: malformed stash reconciliation inventory

## Finding

Cycle 413 covers an exception while reading the complete stash inventory after an ambiguous stash-store outcome. The adjacent boundary is a successful command wrapper that returns malformed inventory text. A zero exit status is not proof that the returned inventory is structurally usable.

## Regression contract

A deterministic local Git repository starts with two ordered stashes. The newest prefix entry is dropped. The first reverse-order stash-store completes its side effect, then its wrapper reports an error. The subsequent full-inventory command returns malformed output without raising an exception.

The helper must:
1. issue exactly one store command;
2. attempt exactly one complete inventory reconciliation;
3. reject the malformed inventory with activation_receipt_stash_failed;
4. stop without retrying or attempting an unverified repair; and
5. leave the independently observed actual stash inventory intact.

The test checks the actual stash inventory after leaving the mocked command boundary.

## Verification

Dedicated exact-head CI compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. Do not mark verified until all six jobs pass on the final head.

## Scope and safety

Regression test, documentation and dedicated exact-head CI only. No production recovery code, live activation, stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, Project 2 behavior, credentials, paid services or new dependencies changed.

Draft/unmerged; stacked directly on Project 4 Spiral cycle 413 (#854). No merge to main.
