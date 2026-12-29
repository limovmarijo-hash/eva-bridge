# Project 4 — Spiral cycle 106: Linux successful cleanup idempotency

Date: 2026-12-29

## Starting evidence

Cycle 105 verified that Windows handle-bound cleanup after successful publication performs one rename and one disposition, closes the descriptor, removes the private pathname, and returns false without another native operation on a second cleanup call.

The corresponding Linux O_TMPFILE success path also needs a direct regression contract. After publication, cleanup must close the unnamed temporary descriptor exactly once; a repeated cleanup must not close it again or affect the published response.

## Isolated regression

- Create an unnamed Linux O_TMPFILE and publish its exact payload into an inbox.
- Wrap the real os.close only during cleanup and count calls.
- Require the first cleanup call to return true and the second call to return false.
- Require exactly one close of the temporary descriptor, closed == true, and no private pathname.
- Require the published response bytes and inbox directory entry to remain unchanged.

This is test and documentation only. It does not change production cleanup behavior.

## Acceptance gate

Require exact-head Project 4 portable-core CI on Python 3.10–3.14 and Windows. Inspect Linux logs for the new test name and Windows logs for the prior cycle-105 Windows test. Any test failure must fail its job.

## Safety boundary

Draft only; no merge to main, no local Lenovo deployment, no stable runtime or activation changes, no secrets, paid services, new dependencies, or financial activity.
