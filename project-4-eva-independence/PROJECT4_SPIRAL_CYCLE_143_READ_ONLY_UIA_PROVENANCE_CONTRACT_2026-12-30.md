# Project 4 — Spiral cycle 143: guard the read-only UIA provenance contract

## Objective

Continue cycle 142 by protecting the newly added UIA provenance inventory against future accidental expansion into page/composer content or interaction.

## Change

Add a portable Python unittest that reads the PowerShell probe source and checks:
- Edit and Document enumeration remains bounded;
- only the intended provenance fields are emitted;
- RuntimeId lookup remains optional and failure-tolerant;
- page/composer text access and UI interaction APIs are absent;
- the sole ValuePattern read remains scoped to the Chrome omnibox URL classification, while the raw URL is not emitted.

## Verification boundary

These are static source-contract tests plus the existing PowerShell 7 / Windows PowerShell 5.1 parser checks. They do not prove live UIA behavior, identify the correct composer, validate a thread ID, or authorize a send. A read-only local staging observation remains a separate gate.

## Safety and scope

No production runtime, activation, scheduler, Bridge, Chrome session, SQLite, Ollama, model, or installed files changed. No user content is read or published. Draft/unmerged; no merge to main. Free-only; no secrets.
