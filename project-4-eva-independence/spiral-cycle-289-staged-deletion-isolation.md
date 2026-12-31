# Slobodna Eva — Spiral cycle 289: preserve staged deletions during receipt publication

## Finding

Cycle 288 verifies that staged tracked modifications and staged additions remain local while a synthetic activation receipt is published. A staged deletion is another index state that must not be swept into the receipt commit.

## Regression

Extend the temporary local/bare-remote integration test to:
- Commit a baseline tracked file and a second file.
- Stage a modification to the first file, a deletion of the second, and an unrelated new file.
- Publish a synthetic activation receipt.
- Verify the remote retains both baseline files unchanged and receives only the receipt.
- Verify the modification, deletion, and addition remain staged locally.

Production receipt logic remains unchanged.

## Spiral verification

Discover → analyze → smallest change → exact-head tests → independent verification. Run the full consumer suite and compilation on Python 3.10–3.14 plus Windows.

## Safety and scope

Temporary repositories and synthetic receipts only. No live activation, Bridge dispatch, scheduler, Chrome/UIA, SQLite, Ollama, stable local runtime, credentials, paid services, or dependencies changed. Draft/unmerged; stacked on Project 4 Spiral cycle 288 (#622), not main.
