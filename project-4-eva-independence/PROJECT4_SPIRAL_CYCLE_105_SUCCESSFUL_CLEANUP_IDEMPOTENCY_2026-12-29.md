# Project 4 — Spiral cycle 105: successful cleanup idempotency

Date: 2026-12-29

## Starting evidence

Cycle 104 verified that repeating cleanup after either initial handle-rename failure or post-rename disposition failure performs no second native operation and preserves the first failure's filesystem state.

The complementary successful path also needs an explicit contract: after the private link is successfully renamed and disposed, a repeated cleanup call must not issue another native operation or disturb the directory.

## Isolated regression

- Execute the real Windows handle-bound rename and disposition operations through a counting proxy.
- Require the first cleanup call to return true and the second call to return false.
- Require exactly one rename (information class 22) and one disposition (class 21) call.
- Require the descriptor to be closed, the original private pathname absent, and the temporary directory empty.

This is test and documentation only. It does not change production cleanup behavior.

## Acceptance gate

Require exact-head Project 4 portable-core CI on Python 3.10–3.14 and Windows. Inspect the Windows log for the new test name and require the job to fail on any Python test error.

## Safety boundary

Draft only; no merge to main, no local Lenovo deployment, no stable runtime or activation changes, no secrets, paid services, new dependencies, or financial activity.
