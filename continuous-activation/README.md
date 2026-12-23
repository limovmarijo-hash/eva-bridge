# EVA Continuous Activation — Foundation

This is an isolated deployment candidate. It does not modify the existing Windows launcher, Task Scheduler, or the currently deployed Hello World Worker.

## Current capability (honest scope)

- Cloudflare Cron Trigger requests one cycle every 15 minutes (96 scheduled invocations/day).
- Each cycle reads and writes one persistent KV state record and increments a counter.
- `GET /` and `GET /health` expose the current service mode and persisted state.
- Optional authenticated `POST /wake` records a manually requested heartbeat when `WAKE_TOKEN` is configured.

**This is not yet an autonomous AI agent.** It proves scheduling plus persistence only. It does not call a model, select/execute research tasks, or think between invocations.

## Free-plan and cost constraints

Cloudflare's current published Workers Free limits include 100,000 requests/day, 5 Cron Triggers/account, and 10 ms CPU per Cron invocation. At 15-minute intervals this design uses 96 scheduled invocations/day and one Cron Trigger. Workers KV Free includes 1,000 writes/day; this design performs one write per scheduled invocation (96/day) and one read per invocation. Limits are account-wide where Cloudflare specifies them; check current account usage before deployment. If a quota is exceeded, operations fail rather than this design intentionally upgrading the account.

Workers AI currently publishes a free allocation of 10,000 Neurons/day, but this is not unlimited and some models require a paid billing method. Model inference is deliberately excluded from this first proof. Any later model adapter must use only a model eligible on the no-billing Free plan, enforce a strict daily budget, and stop on quota/authentication errors. Never switch plans, add a payment method, or enable paid usage.

## Required one-time KV setup (Wrangler requires a namespace ID)

The namespace is **not** auto-created by the current Wrangler configuration. Create it once in the Cloudflare dashboard under Workers & Pages > KV, or with an authenticated Wrangler CLI:

```bash
npx wrangler kv namespace create EVA_STATE
```

Copy the returned namespace ID into `wrangler.jsonc` at `kv_namespaces[0].id`, replacing `REPLACE_WITH_EVA_STATE_KV_NAMESPACE_ID`. Do not commit credentials or secrets. The namespace ID is an account resource identifier, not an API secret, but keep the deployed config aligned with the actual namespace.

## Deploy and verify

From this directory, with an authenticated Cloudflare account:

```bash
npx wrangler deploy
```

Confirm the deployment preview does not request a paid plan or billing method. Then inspect Workers & Pages > eva-continuity-core > Triggers and confirm the Cron Trigger is listed. Cloudflare notes that Cron changes can take several minutes to propagate.

Call `/health` twice, separated by at least 15 minutes. Confirm that `cycle_count` increases and `last_cycle.trigger` records the Cron expression. Confirm the KV state survives separate invocations.

## Acceptance criteria before adding AI

1. Deployment succeeds on Workers Free without adding billing.
2. `/health` returns `mode: heartbeat_only_no_model_inference`.
3. At least two scheduled invocations are recorded, not merely manual HTTP requests.
4. The counter increases across separate invocations and the persisted state is readable.
5. Existing Windows automation remains untouched.

Only after these tests pass should the next isolated change add a bounded task queue and model adapter. The next agent version must select one small task per invocation, save its plan/result/checkpoint, recover safely after failure, and never describe a heartbeat as completed cognitive work.
