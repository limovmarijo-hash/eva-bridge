# EVA continuity audit — 2026-12-27

## Scope
Reconcile the 2026-12-26 audit with current GitHub state, inspect the lease-hardening implementation and its CI, and refresh public technical research.

## Material correction to prior audit
The 2026-12-26 audit said PR #10 could not be found and treated its claimed implementation as erroneous. That conclusion was caused by an inadequate search query, not by absence of the PR.

Direct repository-scoped search on 2026-12-27 found:
- Draft PR #10: https://github.com/limovmarijo-hash/eva-bridge/pull/10
- Title: Harden EVA task leases with claim-token ownership
- State: open, draft, unmerged; base main; mergeable true.
- PR head SHA: b69fd803a5ee04aeaec357512b69b7f68fc52a63.
- Lease implementation branch: eva/lease-token-hardening-2026-12-25.

The branch file was fetched and inspected. It contains:
- cryptographically random claim tokens;
- claim tokens returned by wake and required for complete/block;
- unexpired lease ownership validation;
- BEGIN IMMEDIATE around recovery/claim and finish;
- expiry of the exact old cycle before reclaim;
- additive migration of claim_token columns;
- integrity check for running tasks without a matching running cycle.

## CI evidence
GitHub Actions workflow run 51749030858 for PR head b69fd803a5ee04aeaec357512b69b7f68fc52a63 completed successfully.
Both jobs succeeded:
- test (3.11): regression test step and py_compile step succeeded.
- test (3.14): regression test step and py_compile step succeeded.

The test file tests/test_eva_state.py was fetched from the branch. It includes eight tests:
1. stale worker cannot complete after reclaim;
2. stale worker cannot block after reclaim;
3. old cycle becomes expired on reclaim;
4. dependency gating;
5. missing dependency fails verification;
6. non-positive lease rejected;
7. concurrent workers claim distinct tasks;
8. additive legacy database migration.

This is strong CI evidence for the isolated code branch. It is not proof of a local Lenovo/Termux runtime test or production deployment.

## Default branch / rollout
The default branch remains main. Its eva_state.py was fetched and still contains the earlier tokenless lease implementation. PR #10 has not been merged. Do not claim the protection is deployed on main or installed on the user's Windows/Android devices.

PR #10 explicitly leaves bridge.ps1 unchanged. Remote complete/block must not be exposed until the PowerShell bridge gets a safe structured interface that carries the claim token without unsafe shell interpolation.

## Other current repository work
Open drafts include Project 4 handoff work, notably PR #28 for supervised reuse of an existing ChatGPT window. Its description requires a supervised local UI Automation verification before merge/install. No such local verification was performed in this run.

Recent workflow run 52013609927 (2026-12-26 21:48 UTC) on branch eva/fix-desktop-text-input-2026-12-26 completed successfully, but it is unrelated to lease PR #10 and is not evidence of an end-to-end Lenovo ChatGPT handoff.

## Current public research (checked 2026-12-27)
- Ollama local API: http://localhost:11434/api; OpenAI-compatible local API: http://localhost:11434/v1. Local requests need no API key; direct cloud requests require an Ollama API key. Sources: https://github.com/ollama/ollama/blob/main/docs/api/introduction.mdx and https://github.com/ollama/ollama/blob/main/docs/api/openai-compatibility.mdx
- ROS 2 Lyrical Luth was released 2026-05-22 and is LTS through May 2031. Official source: https://github.com/ros2/ros2_documentation/blob/rolling/source/Releases/Release-Lyrical-Luth.rst

## Decisions and next steps
1. Keep PR #10 draft/unmerged until reviewed; do not merge without explicit user authorization.
2. Add/verify a safe structured PowerShell/SSH lifecycle protocol using the claim token, with tests for hostile text and argument boundaries.
3. Perform supervised local tests on Lenovo and Termux before calling it deployed.
4. Continue Project 4 GPT handoff validation separately; do not conflate CI success with UI round-trip success.
5. Keep existing stable Windows activation tasks and main untouched.

## Confidence
- High: PR #10 exists, is draft/open/unmerged, and the branch contains the described lease-token implementation.
- High: PR #10 CI run 51749030858 and both Python 3.11/3.14 jobs succeeded.
- High: default main still has the old lease implementation.
- Not verified: local Windows/Android deployment, live SSH round trip, or full autonomous task cycle.
