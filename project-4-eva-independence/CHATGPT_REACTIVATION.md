# EVA to ChatGPT handoff — experimental

This is a separate Project 4 adapter. It does not modify Project 1's Windows
activation automation or the EVA Local Bridge allowlist.

## Intended cycle

1. Start the worker once with a mission and a bounded cycle limit.
2. The worker creates a local handoff request and submits it through a
   user-authenticated ChatGPT browser tab.
3. ChatGPT performs one bounded task and ends its response with the exact
   control line EVA_CONTINUE or EVA_STOP.
4. If the response ends in EVA_CONTINUE, the worker automatically queues the
   next prompt in the same conversation. EVA_STOP, a missing control line,
   an error, or the configured cycle limit stops continuation.
5. Every request and response is preserved in the local queue for audit and
   recovery. A restart can reconstruct the next cycle from completed records.

The queue is local-only; prompts and responses are not uploaded to the GitHub relay.
Requests have unique markers, atomic file transitions, bounded sizes, retry limits,
and explicit completed/failed records. Mission cycles use deterministic request IDs
to reduce duplicate queue creation after a restart.

## Current implementation boundary

- chatgpt_handoff.py implements the durable local queue.
- chatgpt_ui_worker.py attaches only to a loopback Chrome DevTools endpoint and
  supports bounded automatic continuation using --mission and --max-cycles.
- The user must launch a dedicated Chrome profile, sign into ChatGPT manually,
  and keep the machine awake and online.
- This is not yet a verified end-to-end loop. ChatGPT's UI can change, authentication
  can expire, usage limits or CAPTCHAs can interrupt work, and responses can time out.
  Continuation is fail-closed: unless the response ends with EVA_CONTINUE, no next
  cycle is queued. The adapter does not bypass platform restrictions.
- This worker is a UI relay, not the local EVA planner. It does not yet import
  ChatGPT's output into the Project 4 task journal or have the local model verify it.

## Isolated manual test

Install Playwright in the Project 4 Python environment:

```powershell
python -m pip install playwright
```

Launch Chrome with a dedicated profile; do not reuse the existing Chrome profile:

```powershell
$Chrome = Join-Path $env:ProgramFiles 'Google\Chrome\Application\chrome.exe'
$Profile = Join-Path $env:LOCALAPPDATA 'EVA\ChatGPTProfile'
New-Item -ItemType Directory -Force -Path $Profile | Out-Null
Start-Process $Chrome -ArgumentList @('--remote-debugging-port=9222', ('--user-data-dir=' + $Profile), 'https://chatgpt.com/')
```

Sign in manually in that profile, then run the new launcher from the Project 4
directory:

```powershell
.\Start-EVA-ChatGPT-Worker.ps1 -Mission "Continue Project 4 — improve Slobodna EVA safely and verify each change." -MaxCycles 10
```

The launcher uses a separate Chrome profile and does not alter the existing
Project 1 Chrome/activation setup. It asks for confirmation after manual sign-in,
then starts the worker.

The worker polls the local queue and automatically submits the next task only when
the preceding ChatGPT response ends with EVA_CONTINUE. Increase max-cycles up to 100
for a longer run. Use Ctrl+C to stop the worker. Default queue:
%USERPROFILE%\.eva\chatgpt-handoff.

Never put passwords, API keys, private documents, or secrets in handoff prompts.

## Not yet implemented

- A supervised Windows logon task for Chrome and the worker.
- Automatic import of ChatGPT results into EVA's Project 4 task journal and
  verification/approval pipeline.
- Local end-to-end verification on the Lenovo.

Those are separate integration and verification steps. This PR does not alter the
existing bridge installer, its task allowlist, local databases, Ollama models,
or Project 1 automation.
