# EVA continuity audit — 2026-12-24

## Scope
Resumed Project 1 (EVA self-development / functional continuity) from the Library diary and current public GitHub repository state. No local Windows or Android execution was available in this session.

## Confirmed repository state
- Repository: `limovmarijo-hash/eva-bridge`
- Audited main commit: `f2070e7bc7dee6e2a257b03d813d67ed1cd61cde`
- `eva_state.py` contains SQLite-backed tasks, cycles, events, lease expiry recovery, and CLI commands.
- `bridge.ps1` exposes only `status`, `list`, `wake`, `history`, and `verify`.
- The current recursive repository tree does not contain `test_eva_state.py`, although the historical Library diary records four tests passing in an isolated Linux environment. The earlier test result is therefore not currently reproducible from a committed test file in this repository.

## New findings
### 1. Stale lease ownership defect — high severity
The current `complete(task_id)` and `block(task_id)` operations identify the task by ID only. They do not prove that the caller still owns the current lease. A worker whose lease expired can therefore complete or block a task after another worker has reclaimed it. In addition, `wake()` requeues expired running tasks without closing the previous running cycle; later completion updates every running cycle for the task.

Required remediation: unique claim token per wake; require token for complete/block; conditional transactional updates; bind cycle to claim token; mark expired cycles on reclaim; deterministic stale-worker and concurrent-claim regression tests.

Tracked: https://github.com/limovmarijo-hash/eva-bridge/issues/2

### 2. SSH bridge lifecycle is incomplete
The store CLI implements `add`, `complete`, and `block`, but the PowerShell bridge allow-list does not expose them. The documented remote path can inspect and claim tasks but cannot complete the lifecycle. Do not expose these operations by interpolating arbitrary task text into shell commands; use validated arguments and a fixed remote dispatcher or safely encoded input. Complete the lease-token fix before exposing complete/block remotely.

Tracked: https://github.com/limovmarijo-hash/eva-bridge/issues/3

## Automation status
The ChatGPT automation `Nastavi AI kontinuitet` was found paused. It was re-enabled without changing its existing daily flexible schedule or prompt. A subsequent read-back confirmed `is_enabled=true`, `schedule_status=active`, timezone `Europe/Zagreb`, and next scheduled run `2026-12-25T08:00:00+01:00`.

Important limitation: this restores a daily scheduled activation; it does not implement immediate self-triggering after each task finishes and is not proof of uninterrupted cognition. The most recent recorded run (2026-12-24) is marked completed but its result text is empty and requires user action.

## Changes made in this cycle
- Created GitHub issue #2 for stale lease ownership and cycle lifecycle.
- Created GitHub issue #3 for incomplete bridge lifecycle and missing committed test artifact.
- Re-enabled the existing daily ChatGPT continuity automation; verified active by read-back.
- No existing local automation scripts, schedules, device files, or repository code were modified.

## Classification
**Confirmed:** the two defects follow directly from the current source; both issues were accepted by GitHub; the daily automation is active after a successful update and read-back.

**Not confirmed:** Windows-to-Termux SSH connectivity, installation of the continuity store on Android, execution of PowerShell bridge scripts, AI provider calls, or robot hardware integration.

**Hypothesis:** fixing lease ownership and completing the remote lifecycle could provide a reliable task-execution substrate for an AI provider adapter. This is not yet a working autonomous agent.

## Next steps
1. Implement and test claim-token ownership and expired-cycle closure in an isolated branch.
2. Commit deterministic regression tests; preserve the four earlier test claims only as historical results until their test source is recoverable.
3. Complete the bridge using safe structured input and integration tests.
4. Only then perform the user-side Termux install/SSH end-to-end check.
5. Add a constrained AI-provider adapter after the storage/bridge lifecycle is proven.
6. Continue the robotics track separately: ROS 2 host, low-level motor/safety controller, sensors, and a physically safe stop path.

## Evidence references
- Source: https://github.com/limovmarijo-hash/eva-bridge/tree/f2070e7bc7dee6e2a257b03d813d67ed1cd61cde
- Bridge source: https://github.com/limovmarijo-hash/eva-bridge/blob/main/bridge.ps1
- Continuity setup: https://github.com/limovmarijo-hash/eva-bridge/blob/main/README_CONTINUITY.md
- Issue #2: https://github.com/limovmarijo-hash/eva-bridge/issues/2
- Issue #3: https://github.com/limovmarijo-hash/eva-bridge/issues/3
