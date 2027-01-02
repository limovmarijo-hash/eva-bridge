# Slobodna Eva — Spiral cycle 416: stop after a multi-stash silent no-op

## Finding

Cycle 415 proves that one successful-but-side-effect-free stash store is detected. A multi-entry recovery still needs an explicit ordering guarantee: a silent no-op on the first store must not be masked by a later store that succeeds.

## Regression contract

A deterministic local Git repository starts with three ordered stashes. The two newest entries are dropped. The first attempted restoration (the older of the missing prefix entries) reports success without performing its side effect.

The helper must:
1. issue exactly one stash-store command;
2. reconcile the complete inventory immediately after that command;
3. compare it with the exact intermediate suffix expected at that point;
4. fail closed with `activation_receipt_stash_failed`; and
5. leave the independently observed stash inventory unchanged, without attempting the later restore.

## Implementation

After every successful stash-store command, the helper reads and validates the complete stash inventory before proceeding. A command error still triggers one final full-inventory reconciliation because the side effect may have completed despite the error result. Each intermediate state is compared against the exact ordered suffix, so a later store cannot conceal an earlier no-op.

## Verification

Dedicated exact-head CI compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. Do not mark verified until all six jobs pass on the final head.

## Scope and safety

Changes are limited to the stash-recovery helper, a deterministic regression test, documentation and dedicated CI. No stable local runtime, Bridge, scheduler, Chrome/UIA, SQLite, Ollama, Project 2 behavior, credentials, paid services or new dependencies are changed.

Draft/unmerged; stacked directly on Project 4 Spiral cycle 415 (#856). No merge to main.
