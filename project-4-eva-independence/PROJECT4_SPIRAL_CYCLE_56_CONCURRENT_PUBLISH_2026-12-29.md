# Project 4 — Spiral cycle 56: concurrent immutable task publication

## Purpose

Cycle 55 proved replay after a fresh OS process. This cycle tests the race that occurs when two independent processes publish the same task ID at nearly the same time.

## Added regression

- Create two independent Git clones of the same temporary bare relay.
- Launch one fresh Python interpreter per clone at the same time.
- Both reconstruct the production Git CLI backend, staging transport, and continuation coordinator.
- Both submit the same task ID, text, persisted thread state, and UTC timestamp.
- Require both processes to exit successfully and return identical queued receipts.
- Read the canonical task from the relay and verify its task ID and expected thread identity.
- Retain the process-restart, byte-preservation, and conflicting-ID regressions.

This exercises both race outcomes: the second writer may observe the first publication before writing, or its non-fast-forward push may be rejected and then accepted only after an exact-byte readback.

## Evidence boundary

Temporary bare Git repository, two local clones, and synthetic task/state only. This does not prove a private staging relay, multi-host deployment, real Bridge dispatch, desktop/UI input, ActivationConsumer, scheduler operation, or real ChatGPT round-trip.

No production Bridge code, stable runtime, scheduler, local Windows configuration, SQLite/Ollama state, or `main` changes. Draft only; no merge, secrets, paid services, new dependencies, or financial activity.
