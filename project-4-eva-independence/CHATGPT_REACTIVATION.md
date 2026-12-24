# EVA to ChatGPT handoff — experimental

This is a separate Project 4 adapter. It does not modify Project 1's Windows
activation automation or the EVA Local Bridge allowlist.

## Intended cycle

1. EVA completes a bounded task and records it in the Project 4 task journal.
2. A supervisor writes a local handoff request to the pending queue.
3. The ChatGPT UI worker claims one request, sends it through a user-authenticated
   ChatGPT browser tab, and waits for the response.
4. The response is stored in the local completed queue for EVA to consume.
5. EVA verifies the response, updates its journal, selects the next task, and repeats.

The queue is local-only; prompts and responses are not uploaded to the GitHub relay.
Requests have unique markers, atomic file transitions, bounded sizes, retry limits,
and explicit completed/failed records. Before resending a stale request, the worker
checks whether its marker is already present in the conversation.

## Current implementation boundary

- chatgpt_handoff.py implements the durable local queue.
- chatgpt_ui_worker.py is an optional Playwright adapter attached only to a loopback
  Chrome DevTools endpoint.
- The user must launch a dedicated Chrome profile, sign into ChatGPT manually,
  and keep the machine awake and online.
- This is not yet a verified end-to-end loop. ChatGPT's UI can change, authentication
  can expire, usage limits or CAPTCHAs can interrupt work, and responses can time out.
  The adapter stops on these conditions; it does not bypass them.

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

Sign in manually in that profile, then run:

```powershell
python chatgpt_ui_worker.py --once
```

Default queue: %USERPROFILE%\.eva\chatgpt-handoff. Enqueue a request:

```python
from pathlib import Path
from chatgpt_handoff import HandoffQueue
queue = HandoffQueue(Path.home() / ".eva" / "chatgpt-handoff")
request_id = queue.enqueue("Continue Project 4", "Perform one safe, bounded task and report test evidence.")
print(request_id)
```

Never put passwords, API keys, private documents, or secrets in handoff prompts.

## Not yet implemented

- Automatic handoff creation from AutonomousTaskLoop after each task.
- Automatic consumption of completed ChatGPT responses by EVA's planner.
- A supervised Windows logon task for Chrome and the worker.
- Local end-to-end verification on the Lenovo.

Those are separate integration and verification steps. This PR does not alter the
existing bridge installer, its task allowlist, local databases, Ollama models,
or Project 1 automation.
