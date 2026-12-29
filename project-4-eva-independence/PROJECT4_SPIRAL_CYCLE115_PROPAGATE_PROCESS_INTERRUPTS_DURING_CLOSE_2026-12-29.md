# Project 4 — Spiral cycle 115: propagate process interrupts during Windows handle cleanup

Date: 2026-12-29

## Newly isolated control-flow boundary

Cycle 114 correctly preserves a primary publication exception when ordinary directory-handle cleanup raises a secondary exception. Its implementation catches `BaseException`, however, which also includes process-control signals such as `KeyboardInterrupt` and `SystemExit`.

Suppressing a process interrupt while another publication exception is active can prevent a requested cancellation from taking effect.

## Isolated correction

- Catch ordinary `Exception` from directory-handle cleanup when preserving an active publication failure.
- Continue to propagate a close exception when no publication exception is already active.
- Do not suppress `KeyboardInterrupt` or other `BaseException` control-flow signals.
- Add a Windows-only regression that performs the real handle close and then raises `KeyboardInterrupt` during a no-replace collision.
- Require the interrupt to propagate, the pre-existing target bytes to remain unchanged, and the temporary private file to remain safely cleanable.
- Preserve the cycle-114 ordinary close-exception regression and all cycle-105 through cycle-114 publication/cleanup regressions.

No change to the stable Bridge runtime, importer protocol, activation, scheduler, publication naming, no-replace semantics, or local Lenovo installation.

## Verification gate

Require exact-head Project 4 portable-core CI on Python 3.10–3.14 and Windows/PowerShell. Inspect the Windows log to confirm the new interrupt regression and the cycle-114 exception-preservation regression both execute and pass.

Draft only; no merge to main, no local Lenovo deployment, no stable runtime or activation changes, no secrets, paid services, new dependencies, or financial activity.
