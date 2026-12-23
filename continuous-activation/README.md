# EVA Continuous Activation — Foundation

This directory is an isolated deployment candidate. It does not modify the existing Windows launcher, Task Scheduler, or the currently deployed Hello World Worker.

## What this version actually does

- Cloudflare Cron Trigger requests one scheduled cycle every 15 minutes.
- The Worker stores a durable heartbeat and monotonically increasing cycle counter in a KV namespace.
- `GET /` and `GET /health` expose the current service mode and persisted state.
- An optional authenticated `POST /wake` can record a manually requested heartbeat when a `WAKE_TOKEN` secret is configured.

**Important:** this is a scheduler + persistence proof, not yet an autonomous AI agent. It does not call an LLM, select tasks, or claim to think between runs. That next layer must be added only after the free-usage limits and any model-inference allowance are verified. No Workers AI inference is invoked by this version.

## Cost and safety posture

- Designed for the Cloudflare Workers Free plan: 96 scheduled invocations/day and one KV write per invocation, below the published Workers Free request and KV write quotas at the time this file was prepared.
- No paid-plan setting, billing upgrade, payment method, external API, model inference, or secret is required for the heartbeat path.
- If the account is upgraded to a paid plan or the free quotas change, reassess before deployment.
- KV namespace is declared without an ID so Wrangler can provision it during deployment; confirm Cloudflare's deployment preview/account plan before accepting any change.
- Do not expose `WAKE_TOKEN` in source control. Configure it only as a Worker secret if manual wake is needed.

## Deploy when ready

From this directory, using an authenticated Cloudflare account and Wrangler:

```bash
npx wrangler deploy
```

The Wrangler config is the source of truth for the Cron Trigger. After deployment, inspect the Worker in Cloudflare and verify that the trigger is listed. Wait for propagation (Cloudflare documents that Cron changes can take several minutes, up to 15 minutes), then call `/health` twice, separated by at least 15 minutes, and verify that `cycle_count` increases and `last_cycle.trigger` records the Cron expression.

## Acceptance test

1. Deployment succeeds without switching to a paid plan or adding billing.
2. `/health` returns `mode: heartbeat_only_no_model_inference`.
3. After at least two scheduled windows, `cycle_count` increases by at least two.
4. KV state survives separate invocations.
5. Existing Windows automation remains untouched.

Only after these tests pass should the next branch add a bounded task queue and model adapter. Model calls are deliberately excluded here because inference billing/free allowances must be verified independently.
