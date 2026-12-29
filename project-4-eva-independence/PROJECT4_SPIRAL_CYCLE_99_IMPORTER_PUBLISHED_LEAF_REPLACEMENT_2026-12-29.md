# Project 4 — Spiral cycle 99: importer acknowledgement after published-leaf replacement

## Objective

Extend cycle 98's importer-level inbox-directory replacement regression to the final published response leaf. The test targets the interval between the importer's first post-publication inode check and its final inode check.

## Regression scenario

- Run the real `Relay.import_gpt_responses` path with a valid synthetic response receipt.
- Allow the production helper to publish the response into the inbox.
- At the final target identity check, replace the published pathname with a different file.
- Require the importer to return zero imported responses, preserve the competing replacement bytes, create no processed marker, and leave no private response-temp pathname.

This exercises the importer's fail-closed acceptance decision after a real filesystem mutation; it does not change production code or helper semantics.

## Scope and limits

Test and evidence note only. No production Bridge code, installer pin, local runtime, stable activation, configuration, or main changes. The test uses a deterministic filesystem mutation seam and hosted CI; it does not prove behavior on the user's local Windows 10 Lenovo or establish real ten-minute ChatGPT activation.

Draft only. No merge, secrets, paid services, new dependencies, or financial activity.
