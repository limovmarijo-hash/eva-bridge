# Project 4 — Spiral cycle 108: Windows cleanup idempotency after publication collision

Date: 2026-12-29

## Starting evidence

Cycle 105 verified Windows cleanup idempotency after successful publication. Cycles 106 and 107 verified Linux cleanup idempotency after successful publication and after a no-replace publication collision.

The Windows no-replace publication collision path also needs a direct idempotency contract: after publication is rejected, the original private temporary file must remain safely cleanable, and repeated cleanup must issue no second native operation.

## Isolated regression

- Pre-create an inbox target with known bytes.
- Attempt to publish a distinct payload through the real Windows production helper and require FileExistsError.
- Execute the real handle-bound rename and disposition operations through a counting proxy.
- Require the first cleanup call to return true and the second to return false.
- Require exactly one rename (information class 22) and one disposition (class 21) call.
- Require the descriptor to be closed, the original private pathname absent, and the pre-existing target bytes unchanged.

This is test and documentation only. It does not change production cleanup behavior.

## Acceptance gate

Require exact-head Project 4 portable-core CI on Python 3.10–3.14 and Windows. Inspect Windows logs for this new collision test and preserve the cycle-105 Windows success-idempotency test and cycle-106/107 Linux tests. Any test failure must fail its job.

## Safety boundary

Draft only; no merge to main, no local Lenovo deployment, no stable runtime or activation changes, no secrets, paid services, new dependencies, or financial activity.
