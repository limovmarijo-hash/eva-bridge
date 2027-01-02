# Slobodna Eva — Spiral cycle 419: preflight stash inventory before the first restore

## Finding

Cycles 417–418 cover concurrent stash insertion and deletion between individually verified prefix restorations. A separate race exists before the first restore: the caller observes the stash inventory, another local Git writer changes it, and recovery begins with a stale snapshot.

## Regression contract

A deterministic local repository starts with three ordered stashes and drops the two newest entries. Before the recovery helper starts, an independent writer inserts a new stash. The helper must compare the complete current inventory with the exact expected suffix before issuing any `git stash store`.

On mismatch it must fail closed with `activation_receipt_stash_failed`, issue zero store commands, perform exactly one preflight inventory read, and preserve the independently modified stash inventory and payloads.

## Implementation

The recovery helper now performs this exact-suffix preflight immediately before the first mutation. Per-store inventory verification and the existing ambiguous-error reconciliation remain unchanged.

## Verification

Dedicated exact-head CI compiles Project 4 and runs the full consumer/Spiral regression suite on Windows and Python 3.10–3.14. Do not mark verified until all six jobs pass on the final head.

## Scope and safety

A narrow fail-closed guard plus regression test, documentation and dedicated CI. No Bridge, scheduler, Chrome/UIA, SQLite, Ollama or local runtime changes; no Project 2 behavior, credentials, paid services or new dependencies. No merge to main.
