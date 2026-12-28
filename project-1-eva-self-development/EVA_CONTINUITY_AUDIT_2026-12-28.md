# EVA continuity audit — 2026-12-28 08:22 Europe/Zagreb

## Scope
Reconcile current Project 1 / Project 4 work against the repository and current public technical documentation. No local Windows or Android execution was available in this run.

## Repository baseline and current drafts
The repository README confirms three separate areas: Project 1 self-development, Project 2 PAPER crypto research, and historical archive. It requires activation-level evidence for autonomy claims and forbids treating crypto results as Project 1 evidence.

Repository-scoped GitHub search returned these active Project 4 drafts:
- PR #46: isolated confirmed ChatGPT thread identity state store. Its description reports 232/232 tests passed on Python 3.10–3.14 and PowerShell 7 / Windows PowerShell 5.1 syntax checks at exact tested head d892d4411b7e532c7535dde2127045aa593c738f. A later exact-head CI run 52235226185 passed after an evidence-only update. It is not integrated into the stable launcher, scheduler, Bridge or Consumer. Independent receipt production from the correct foreground Chrome UIA control and supervised Lenovo verification remain missing.
- PR #48: reject symlinked thread-state parent paths, stacked on #46. Exact executable/test head 73f9de4a7c68a23ba1bd0a8463cf450cdae5122d passed Python 3.10–3.14 and PowerShell syntax CI (run 52237752369). Current head 6441d506012fe3e140d072ba90b2530f430ac4bd adds only an evidence note. This is a defensive preflight, not a race-free filesystem sandbox; Windows ACL and local junction/reparse behavior remain unverified.
- PR #44 is an earlier isolated durable thread identity contract; CI evidence is 6/6 jobs on exact head 4ebdd0009a30b60526e65ebb89badbd1ae53e7e4. PR #46 adds monotonic state handling; #48 adds parent-path checks.
- PR #10 lease-token hardening remains an independent draft. The 2026-12-27 audit verifies eight regression tests and CI run 51749030858 passed on Python 3.11 and 3.14. Main still contains the older tokenless implementation. Do not describe this as deployed.
- PR #7 remains a draft for the reciprocal Local Bridge / GPT handoff. Its description says the Lenovo full round-trip has not been completed; its event-to-response pipeline remains implemented in code but not operationally proven locally.

All PRs remain draft/unmerged according to current repository-scoped search. No PR was merged or modified in this audit.

## Open lifecycle issues
- Issue #2 records stale-worker completion/blocking and expired-cycle closure defects in the main-branch task store; PR #10 is the isolated fix.
- Issue #3 records that main's PowerShell bridge exposes status/list/wake/history/verify but not a safe full add/complete/block lifecycle. It requires claim-token-aware structured dispatch and mocked SSH plus real Termux tests before end-to-end use.
Both remain open.

## Android / SSH checkpoint from the current conversation
User-reported Termux facts: whoami returned u0_a379; Python 3.14.10 and OpenSSH 10.6p2 are installed; sshd -p 8022 was launched and pgrep -a sshd returned PID 26528; Android Wi-Fi IP reported in Android settings is 192.168.1.4.
Not yet verified: Windows TCP connectivity to 192.168.1.4:8022, SSH authentication, key exchange, or any task operation over SSH. Do not infer that the SSH path is working from the existence of the sshd process alone.

## Current public technical checks — 2026-12-28
- Ollama official API documentation confirms local base URLs http://localhost:11434/api and http://localhost:11434/v1. Local API calls do not require authentication. Direct cloud calls to ollama.com require an API key; keep keys outside source control. Sources: https://github.com/ollama/ollama/blob/main/docs/api/introduction.mdx and https://github.com/ollama/ollama/blob/main/docs/api/authentication.mdx
- ROS 2 Lyrical Luth is an LTS release announced 2026-05-22 and supported through May 2031. Official source: https://github.com/ros2/ros2_documentation/blob/rolling/source/Releases/Release-Lyrical-Luth.rst
These are architecture research findings, not evidence that Ollama or ROS 2 has been installed or connected locally.

## Highest-value next steps
1. Keep PR #46/#48 isolated. Remaining acceptance gate: independently sourced activation correlation ID and expected thread ID, then supervised Windows UIA validation against the actual Lenovo Chrome session. Do not install or integrate based on CI alone.
2. Keep PR #10 draft until reviewed; its claim token must be carried by a safe structured bridge interface before remote complete/block can be enabled.
3. For Android, obtain the Windows TCP test result for 192.168.1.4:8022, then verify SSH key authentication. Do not expose password authentication or arbitrary shell dispatch.
4. Only after transport is verified, implement/test the narrow claim-token-aware structured lifecycle protocol.
5. Keep stable 10-minute Windows activation and existing scheduled task unchanged.

## Evidence classification
Confirmed from GitHub tool results: repository map, open draft PR descriptions and their stated exact-head CI evidence, open issues #2/#3, and the 2026-12-27 audit contents.
User-reported but not independently verified by this run: Termux package versions, sshd process PID and Android IP.
Not established: Windows-to-Android network reachability, authenticated SSH, local installation of PR code, full GPT response round-trip, or autonomous continuous operation.