# EVA continuity work log — 2026-12-25

## Starting point
Continued from the 2026-12-24 audit. Current repository source was re-fetched from GitHub before editing. The audited `main` still had:
- task completion/blocking keyed only by task ID, not lease ownership;
- lease expiry requeue without closing the previous running cycle;
- no committed `tests/test_eva_state.py`;
- PowerShell bridge allow-list limited to status/list/wake/history/verify.

## Changes in this cycle
Created isolated branch `eva/lease-token-hardening-2026-12-25` and draft PR #10:
https://github.com/limovmarijo-hash/eva-bridge/pull/10

Commits:
- `691f7b553861cbb0c64fec60c989e2c5818d2061` — claim-token ownership in `eva_state.py`
- `b00b3cac222e8cc977dab00df97c6a0042ed8b27` — initial regression tests
- `49fddd2eebdbd5c4192c772eb026b5c9e4d68d19` — GitHub Actions workflow
- `3db930d47f1a89c7ac47ad6625aaf3fb03f0935c` — added concurrency and legacy DB migration tests

### Implementation intent
- Each wake issues a fresh random claim token.
- complete/block require the current token and a lease that has not expired.
- claim recovery and selection are serialized with `BEGIN IMMEDIATE`.
- an expired claim closes only its matching cycle as `expired`.
- migration adds nullable token columns to older databases.
- verify checks that every running task has a matching running cycle and claim token.
- non-positive leases are rejected.

### Regression coverage now present
1. stale worker cannot complete after reclaim;
2. stale worker cannot block after reclaim;
3. prior cycle is marked expired on reclaim;
4. dependent task remains queued until parent completes;
5. missing dependency is not woken and causes verify failure;
6. non-positive lease is rejected;
7. concurrent workers claim distinct tasks;
8. an existing pre-token SQLite database is migrated additively.

## Validation status
GitHub Actions run `51748879768` completed successfully for both Python 3.11 and Python 3.14. Both jobs report success for unittest discovery and `py_compile`. That run covered the first six tests, before the final two concurrency/migration tests were added in commit `3db930d`. The latter two tests are committed but their own CI result was not yet visible at the end of this cycle.

No local Windows or Termux execution occurred in this cycle.

## External research
- Ollama documents a local API at `http://localhost:11434/api` and OpenAI-compatible endpoint at `http://localhost:11434/v1`; local requests need no API key. Direct hosted cloud calls require a key. This supports a no-paid-API local adapter as a future integration path:
  https://github.com/ollama/ollama/blob/main/docs/api/introduction.mdx
  https://github.com/ollama/ollama/blob/main/docs/api/authentication.mdx
- ROS 2 release documentation lists Jazzy as supported through May 2029, with Ubuntu 24.04 amd64/arm64 as Tier 1. This is a plausible later robotics middleware baseline, not a current hardware implementation:
  https://www.openrobotics.org/blog/2024/5/ros-jazzy-jalisco-released
  https://github.com/ros2/ros2_documentation/blob/rolling/source/Releases.rst

## Still open
- CI result for the latest two tests in PR #10.
- Update the Windows bridge with a safe structured interface; do not expose completion/blocking until it passes the claim token.
- Verify SSH Windows -> Android. Android Termux reported `sshd` process and user `u0_a379`, IP supplied as `192.168.1.4`, but no successful Windows TCP/SSH result has been provided.
- No AI-provider adapter or robot hardware work was performed.

## Classification
**Confirmed:** branch and draft PR exist; four commits were accepted; the first six tests and compilation passed on Python 3.11 and 3.14; current Ollama and ROS 2 public docs were reviewed.

**Not confirmed:** final two tests pass; Windows-to-Termux network path works; Termux store is installed; any autonomous AI loop or robot is operating.

**Next step:** obtain CI results for commit `3db930d`, fix any failures, then design the bridge protocol around structured JSON input and claim tokens.
