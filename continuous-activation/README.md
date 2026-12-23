# EVA Continuous Activation — completion-chained prototype

**The next activation must begin as soon as the previous activation completes.** There is no 15-minute Cron schedule and no intentional interval between cycles.

A single Cloudflare Durable Object serializes the chain and stores state in SQLite. An authenticated one-time POST /start starts it. Each alarm invocation performs one bounded cycle, persists the result, then schedules the next alarm with setAlarm(Date.now()). POST /pause stops the chain; GET /health reports state.

Cloudflare alarms are asynchronous and normally run shortly after the requested time, but maintenance/failover can delay them. This is completion-driven, not hard real-time.

## Current limitation
The cycle body is only a heartbeat placeholder. It does not yet select tasks, perform research, or call an AI model. The real task executor, checkpoint recovery, model adapter, and usage guard are still required.

## Free-plan safety
Durable Objects are available on Workers Free with SQLite storage. Published Free allowance includes 100,000 requests/day and 13,000 GB-s/day; alarm invocations count as requests. An immediate infinite chain can consume the allowance. **Do not start unattended until a hard daily cycle budget and stop condition are implemented and tested.** Do not upgrade or enable paid usage. Check account-wide consumption before deployment.

No KV namespace or Cron Trigger is needed. Set a Worker secret named CONTROL_TOKEN before exposing start/pause. Deploy with authenticated Wrangler only after implementing the daily budget. Confirm no Cron Trigger exists. The existing Windows automation and current Hello World Worker remain untouched.
