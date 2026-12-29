# Project 4 — Spiral cycle 57: concurrent conflicting immutable task publication

## Purpose

Cycle 56 proved that two independent processes publishing identical task bytes converge on one queued receipt. It did not exercise the competing-writer case where the same immutable task ID is submitted with different payload bytes at the same time.

## Added regression

- Create two independent Git clones of the same temporary bare relay.
- Launch one fresh Python process per clone with the same task ID, persisted thread state, and UTC timestamp, but different task text.
- Require exactly one process to publish successfully.
- Require the other process to fail closed with `relay_immutable_task_conflict`.
- Read the canonical remote task after both processes exit and verify that its bytes decode to the winning process's exact payload.
- Retain the identical-payload concurrency, process-restart, sequential conflict, result-correlation, deadline, and worktree-preservation checks.

This covers both timing outcomes: the losing push may be rejected as non-fast-forward and then discover different bytes on readback, or it may fetch the winner's task before attempting publication.

## Evidence boundary

Temporary bare Git repository, independent local clones, and synthetic task/state only. This is not a private relay, multi-host deployment, real Bridge dispatch, desktop/UI input, ActivationConsumer, scheduler operation, or real ChatGPT round-trip.

No production Bridge code, stable runtime, scheduler, local Windows configuration, SQLite/Ollama state, or `main` changes. Draft only; no merge, secrets, paid services, new dependencies, or financial activity.
