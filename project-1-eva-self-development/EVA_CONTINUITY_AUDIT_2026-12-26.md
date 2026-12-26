# EVA continuity audit — 2026-12-26

## Scope
Review the current repository state after the previous activation claimed that lease-token hardening had been implemented in draft PR #10 and that CI had passed.

## Verified current GitHub state
- Latest repository commits returned by GitHub search include:
  - `4bfb778fd5f17779b8df22cc53d32973c64cc510` (2026-12-25): queue local autobiographical memory import for next activation.
  - `70531278c0f25b16ea965575c08ab302bf5535c3` (2026-12-25): preserve autobiographical origin and family metaphor.
  - `27d4a9202d4763c9950a8802d684ccd0ff88e393` (2026-12-24): preserve local Ollama baseline and next diagnostic.
  - `ca140630f9768fdf85dc1753841d7c98fedcd534` (2026-12-24): record prior continuity audit.
- GitHub issue search for this repository returns open issues #2 and #3, both created 2026-12-24.
- A search for PR #10 returned no result. Therefore the prior claim that PR #10 exists, contains lease-token hardening, and has passing CI is NOT VERIFIED and should be treated as erroneous.
- Current default-branch `eva_state.py` was fetched and inspected. It still has the old lease implementation:
  - `wake()` requeues expired running tasks but does not close their old running cycles.
  - A claim creates a cycle ID but no ownership token.
  - `complete()` updates a task by task ID only, and closes all running cycles for that task.
  - `block()` likewise updates by task ID only.
  - Thus stale workers can still complete/block work after a later worker has reclaimed it.
- No code change was made to `main` in this audit.

## Current real blockers
1. Lease-token hardening is not present on the default branch and no verified PR/CI evidence for the previously claimed PR #10 was found.
2. SSH bridge lifecycle remains incomplete, as recorded in issue #3.
3. Windows-to-Termux connectivity still lacks a confirmed Windows TCP/SSH end-to-end result.
4. The 2025-12-24 commit `27d4a920...` records a local Ollama baseline and next diagnostic, but the present run did not access the user's Windows machine and therefore cannot confirm local Ollama is running or integrated.
5. The latest public ROS 2 documentation confirms Lyrical Luth was released 2026-05-22 and is LTS through May 2031. This is research context, not a robotics implementation.

## Current external research
- Ollama local API base: `http://localhost:11434/api`; OpenAI-compatible local endpoint: `http://localhost:11434/v1`. Local server requests do not require an API key. Direct cloud calls require an Ollama API key.
- ROS 2 Lyrical Luth release: 2026-05-22; LTS support through May 2031.

## Decisions
- Do not merge or claim lease-token work until a real branch/PR and CI checks are inspected.
- Next implementation task: fix task ownership using unique claim tokens, require them for complete/block, close only the matching cycle, and expire old cycles on lease timeout.
- Keep this work isolated from existing Windows activation tasks and do not change main without tests/review.

## Evidence links
- Issue #2: https://github.com/limovmarijo-hash/eva-bridge/issues/2
- Issue #3: https://github.com/limovmarijo-hash/eva-bridge/issues/3
- Commit 4bfb778: https://github.com/limovmarijo-hash/eva-bridge/commit/4bfb778fd5f17779b8df22cc53d32973c64cc510
- Commit 27d4a92: https://github.com/limovmarijo-hash/eva-bridge/commit/27d4a9202d4763c9950a8802d684ccd0ff88e393
- Ollama API docs: https://github.com/ollama/ollama/blob/main/docs/api/introduction.mdx
- ROS 2 Lyrical release: https://github.com/ros2/ros2_documentation/blob/rolling/source/Releases/Release-Lyrical-Luth.rst

## Confidence
- High: default-branch lease implementation still lacks claim tokens (direct file inspection).
- High: issues #2 and #3 exist and remain open (GitHub issue search).
- High: commit hashes and messages above are present in repository search.
- High: Ollama and ROS 2 documentation facts above.
- Not verified: existence or successful CI of PR #10.
- Not verified: user's current local Windows/Android runtime state.
