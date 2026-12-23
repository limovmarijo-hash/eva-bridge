# EVA Completion-Chained Self-Activation

## Non-negotiable rule
**The next activation begins as soon as the previous activation has completed.** No 15-minute, hourly, or other fixed wait. Persist the result/checkpoint first, then request the next activation for immediate asynchronous execution.

Cloudflare Durable Object alarms are the candidate mechanism: after a cycle completes, call setAlarm(Date.now()). The platform normally runs it shortly afterward, but maintenance/failover can delay it; this is not hard real-time.

## Each activation
1. Load and validate durable state.
2. Recover interrupted work using checkpoint and idempotency key.
3. Select exactly one next task, prioritizing the user's current objective.
4. Execute one bounded step and independently verify it.
5. Persist result, evidence, checkpoint, and next task.
6. Only after persistence succeeds, schedule the next alarm immediately.
7. End; the alarm invokes the next activation.

## Required durable state
Schema version, running/paused flag, monotonic cycle ID, active task/idempotency key/retry count/checkpoint, bounded queue, recent completed IDs, result/evidence/timestamps, daily usage budget, quota reset, explicit pause/error state.

## Cost and failure controls
Durable Objects are available on Workers Free with SQLite storage. Published allowances include 100,000 DO requests/day, 13,000 GB-s/day, 5 million SQLite row reads/day, and 100,000 SQLite row writes/day. Each alarm counts as a request and each setAlarm() counts as a row write. Current implementation caps attempts at 30,000 per UTC day; with up to three writes per attempt this targets at most ~90,000 writes/day, reserving ~10,000 for control/other account usage. One alarm invocation per cycle is also below the 100,000 DO-request allowance. This does not guarantee the separate 13,000 GB-s/day duration allowance; measure it independently and keep the heartbeat prototype minimal until compute is budgeted. Three consecutive failed cycles pause the chain instead of retrying indefinitely. The cap resets at 00:00 UTC; reaching it pauses the chain. Never upgrade, add billing, or intentionally exceed free usage. Alarm work must be idempotent. Persist failure before continuing. Never silently reset incompatible state.

## Acceptance tests
- One start creates the first activation.
- Each completed cycle persists before scheduling the next.
- No Cron Trigger or fixed 15-minute delay.
- Pause prevents further cycles; resume restarts.
- Three consecutive cycle IDs show previous-cycle completion as trigger.
- Forced interruption resumes from checkpoint without duplicate completion.
- Daily budget stops the chain before any paid usage.

Current Worker is only a heartbeat/chain proof, not a complete autonomous agent.