# Project 4 — Spiral cycle 142: read-only UIA control provenance

## Objective

Continue cycle 141 without attempting interaction. The next safe improvement is to make the bounded Edit and Document inventory identify each observed UIA element more precisely, while still excluding page/composer content.

## Change

For each inventoried Edit or Document element, record:
- control type;
- AutomationId, class name and framework ID;
- native window handle;
- UIA RuntimeId (when the provider exposes it);
- enabled state and keyboard-focus state;
- keyboard-focusable and offscreen state (Edit controls), or offscreen state (Documents).

RuntimeId and native handle are observation metadata, not durable identities. They may change when Chrome rebuilds its accessibility tree or recreates controls. A missing RuntimeId is recorded as an empty array and must not be treated as proof of identity.

## Safety boundary

The probe remains read-only. It does not read control Name, Value, page text, composer text, response text or raw URL. It does not focus, click, type, send, navigate, open/close windows, change tabs or launch processes. No message is sent. No observed thread-ID candidate is promoted to an independently trusted expected ID.

## Verification boundary

The existing Project 4 workflow parses the probe under PowerShell 7 and Windows PowerShell 5.1 and runs portable tests. This is syntax/portable CI evidence only. It cannot establish the live Lenovo HWND/PID, UIA RuntimeIds, document identity or composer identity. The next live step remains a read-only staging observation; any ambiguity must stop the activation path.

## Scope

No changes to stable activation, scheduler, Bridge, Chrome session, SQLite, Ollama, model files or installed runtime. Draft/unmerged; no merge to main. Free-only; no secrets or private UI content published.
