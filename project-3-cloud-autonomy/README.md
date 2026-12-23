# EVA Project 3 — Cloud Autonomy (prototype v0.1)

This directory is intentionally isolated on branch `project-3-cloud-autonomy`.
It does not change the existing Windows automation, Project 1, Project 2, or the repository root context.

## Current status

- Worker source and D1 schema are a local/development prototype.
- No Cloudflare account was inspected or modified by this repository change.
- No D1 database was created and no Worker was deployed.
- The six-hour cron is a proposed initial cadence, not an active schedule.
- The model binding is configured in Wrangler but must not be deployed until the account's actual free plan, model entitlement, and billing controls are verified.

## Safety properties

- Autonomy is disabled by default in Wrangler and requires the explicit string `AUTONOMY_ENABLED="true"` before any model call.
- Internal daily cap defaults to four model attempts, below the architecture's provisional ceiling.
- An attempt is counted before the model request.
- Provider errors that resemble quota/billing/paid-plan failures set durable runtime state to `QUOTA_STOP`.
- A non-READY runtime state prevents a model call.
- Duplicate cron timestamps are ignored through a unique trigger key.
- Model output must be JSON with an existing task ID and bounded text fields.
- The Worker exposes only a read-only health endpoint; it has no arbitrary shell, GitHub write, trading, payment, or messaging capability.
- The internal cap is not a substitute for provider-side quota enforcement.

## Local checks

With Node.js installed:

```sh
npm install
npm test
npm run typecheck
```

## Important limitation

The Worker has not yet been validated against a real Cloudflare runtime or Workers AI response envelope. D1 schema application, Wrangler compatibility, model availability, actual free-tier quota behavior, and ten consecutive cloud cycles remain unverified. Do not deploy until these checks are completed and the zero-cost account gate is satisfied.
