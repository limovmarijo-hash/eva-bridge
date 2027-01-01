# Project 4 — Spiral cycle 147: fail closed on UIA sibling-navigation errors

## Independent finding

Cycle 146 replaced unbounded descendant enumeration with a globally bounded ControlView TreeWalker. Review of the exact cycle-146 source found one incomplete-provider path: exceptions from `GetFirstChild` marked the traversal truncated, but exceptions from `GetNextSibling` only nulled the child reference. The latter could silently shorten a sibling chain and allow the partial inventory to be treated as complete.

## Isolated correction

When `GetNextSibling` throws, set the shared `enumerationTruncated` flag before ending that sibling chain. The existing outer traversal then stops and assigns `uia_enumeration_truncated`, preventing route classification and thread-ID candidate emission from incomplete UIA evidence.

## Regression

Add a source-contract regression that requires the sibling-navigation catch block to set `$enumerationTruncated = $true` before setting `$child = $null`. Existing global node budget, output limits, route-candidate-only semantics, and read-only behavior remain unchanged.

## Spiral decision

This remains a read-only provenance probe. It does not read page/composer content, focus controls, type, send, navigate, open/close windows, or alter the stable Lenovo activation, scheduler, Bridge, Chrome session, SQLite database, Ollama model, or installed files. A structurally recognized conversation route remains an untrusted candidate, never identity proof or send authorization.

## Verification gate

Run exact-head Project 4 CI across Python 3.10–3.14 and Windows PowerShell 7/5.1. CI proves portable tests and syntax only; it cannot prove live Lenovo UIA behavior. Do not attempt a staging send until live read-only provenance is separately observed and reviewed.

Draft/unmerged; stacked on Spiral cycle 146, not main. No paid services, secrets, new dependencies, or user content access.
