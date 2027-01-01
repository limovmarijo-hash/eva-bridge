# Project 4 — Spiral cycle 107: Linux cleanup idempotency after publication collision

Date: 2026-12-29

## Starting evidence

Cycle 106 verified that repeated cleanup after successful Linux O_TMPFILE publication closes the temporary descriptor exactly once and preserves the published response.

The complementary Linux failure path also needs the same idempotency guarantee: when no-replace publication encounters an existing target, cleanup must close the unnamed source once, and a repeated cleanup must neither close it again nor disturb the existing target.

## Isolated regression

- Pre-create an inbox target with known bytes.
- Attempt to publish a distinct payload through the Linux O_TMPFILE path and require FileExistsError.
- Count the real os.close calls made during cleanup.
- Require the first cleanup call to return true and the second to return false.
- Require exactly one close of the temporary descriptor, a closed object, and no private pathname.
- Require the pre-existing target bytes and inbox directory entry to remain unchanged.

This is test and documentation only. It does not change production cleanup behavior.

## Acceptance gate

Require exact-head Project 4 portable-core CI on Python 3.10–3.14 and Windows. Inspect Linux logs for this new collision test and the cycle-106 success test. Preserve the cycle-105 Windows success-idempotency regression. Any test failure must fail its job.

## Safety boundary

Draft only; no merge to main, no local Lenovo deployment, no stable runtime or activation changes, no secrets, paid services, new dependencies, or financial activity.
