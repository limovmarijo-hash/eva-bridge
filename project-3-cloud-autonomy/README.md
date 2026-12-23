# EVA Project 3 — Cloud Autonomy (prototype v0.2)

This branch is isolated from the existing Windows automation, Project 1, Project 2, and repository root context.

## Correct operating model

The primary activation mechanism is **event-driven self-chaining**, not a six-hour timer:
1. An authenticated `POST /start` puts one message on the Cloudflare Queue.
2. The Queue invokes the Worker consumer.
3. The Worker runs one bounded cycle, persists state and memory, then publishes the next message after success.
4. The Queue invokes the next cycle without waiting for a cron schedule.
5. An authenticated `POST /pause` stops the chain before another cycle is queued.

A daily Cron at 00:05 UTC is only a recovery trigger after the internal daily budget reset. It is not the normal activation cadence.

## Safety

- Wrangler default: `AUTONOMY_ENABLED=false`.
- `chain_state` must be `RUNNING` and `runtime_state` must be `READY`.
- The initial internal limit is 100 short model attempts/day; every attempt is counted before inference. This is a conservative starting cap, not a guarantee of zero cost or 24/7 AI availability.
- Workers AI quota/billing errors create durable `QUOTA_STOP`; no paid fallback.
- Queue retry and D1 unique trigger keys prevent repeated inference on a retried message.
- Queue consumer is explicitly sequential (`max_concurrency=1`); messages that exhaust five retries go to a dead-letter queue.
- `/start` and `/pause` require a bearer secret; no secret is stored in this repository.
- No shell, browser, GitHub writes, trading, payment, messaging, or arbitrary external action.

## Current implementation boundary

The agent chooses among existing tasks, records a bounded result and memory, and immediately enqueues the next cycle. When exactly one eligible task remains and it is completed, the model may propose one strictly validated Project 3 follow-up task. If no valid next task is proposed, the chain stops. It still has no browser, shell, or external action tools.

## Free-tier facts

Cloudflare Queues is available on Workers Free with 10,000 operations/day and 24-hour maximum message retention. Workers AI has a 10,000-Neuron daily free allocation. The actual account plan and model entitlement must be verified before deployment.

## No deployment yet

No Cloudflare account, Queue, D1 database, Worker, secret, token, or payment setting has been created or modified. Before deployment, verify the account's Free plan and billing protections, create the Queue and D1, and set `BOOTSTRAP_SECRET` with `wrangler secret put BOOTSTRAP_SECRET`. Do not put that value in Git or chat.
