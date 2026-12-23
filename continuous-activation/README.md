# EVA Continuous Activation — completion-chained prototype

**The next activation must begin as soon as the previous activation completes.** There is no 15-minute Cron schedule and no intentional interval between cycles.

A single Cloudflare Durable Object serializes the chain and stores state in SQLite. An authenticated one-time POST /start starts it. Each alarm invocation performs one bounded cycle, persists the result, then schedules the next alarm with setAlarm(Date.now()). POST /pause stops the chain; GET /health reports state.

Cloudflare alarms are asynchronous and normally run shortly after the requested time, but maintenance/failover can delay them. This is completion-driven, not hard real-time.

## Current limitation
The cycle body is only a heartbeat placeholder. It does not yet select tasks, perform research, or call an AI model. The real task executor, checkpoint recovery, model adapter, and usage guard are still required.

## Free-plan safety
Durable Objects are available on Workers Free with SQLite storage. Current published allowances include 100,000 Durable Object requests/day, 13,000 GB-s/day, 5 million SQLite row reads/day, and 100,000 SQLite row writes/day. Alarm invocations count as requests; each setAlarm() counts as one SQLite row write. The Worker therefore enforces a hard cap of **30,000 activation attempts per UTC day**. A cycle reserves its attempt before work and can use up to three writes (reservation, result, next alarm), targeting at most 90,000 writes/day and leaving a nominal 10,000-write buffer for control operations and other account usage. The same cap is below the 100,000 DO-request allowance because each cycle invokes one alarm. This does **not** mathematically guarantee the 13,000 GB-s/day allowance: compute duration must be monitored separately, and the heartbeat-only prototype is intentionally minimal. Do not run a model or long-running task inside this loop until compute usage is measured and budgeted. Three consecutive cycle failures now pause the chain with `three_consecutive_cycle_failures` rather than retrying indefinitely. The counter resets by UTC date; reaching the cap pauses the chain until explicitly restarted after the next UTC day. Do not upgrade or enable paid usage. Check account-wide consumption before deployment.

No KV namespace or Cron Trigger is needed. Set a Worker secret named CONTROL_TOKEN before exposing start/pause. Deploy with authenticated Wrangler only after implementing the daily budget. Confirm no Cron Trigger exists. The existing Windows automation and current Hello World Worker remain untouched.
