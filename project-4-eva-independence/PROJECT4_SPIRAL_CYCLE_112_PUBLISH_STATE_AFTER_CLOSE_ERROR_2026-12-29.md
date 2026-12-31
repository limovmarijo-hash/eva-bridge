# Project 4 — Spiral cycle 112: publication state after directory-close error

Date: 2026-12-29

## Newly isolated lifecycle boundary

Cycle 111 made descriptor cleanup idempotent when `os.close()` raises after releasing the descriptor. A separate publication boundary remains in the Linux path: `linkat()` can successfully create the public response, after which closing the opened inbox directory descriptor can raise.

Before this cycle, `publish()` set `self.published` only after `_publish_linux()` returned. If the directory close raised after the successful link, the caller received an exception while the target already existed, but the object incorrectly retained `published == False`.

## Isolated correction and regression

- Set `published = True` immediately after successful `linkat()`, before the directory descriptor is closed.
- Preserve propagation of the directory-close exception.
- Simulate a close wrapper that performs the real close and then raises after publication.
- Require the public target and payload to exist and `published` to remain true despite the propagated close error.
- Keep source-descriptor cleanup in the test outside the injected failure.

This changes only the in-memory publication state at the exact successful system-call boundary. It does not change publication naming, no-replace semantics, directory identity checks, cleanup policy, activation, Bridge, scheduler, or stable runtime behavior.

## Verification gate

Require exact-head Project 4 portable-core CI on Python 3.10–3.14 and Windows/PowerShell. Confirm the new regression executes on the Python matrix and the existing Linux/Windows publication and cleanup regressions remain green. Recheck the staging installer source commit and blob integrity pins. Draft only; no merge to main and no local Lenovo deployment.

No stable runtime or activation changes, no secrets, paid services, new dependencies, or financial activity.
