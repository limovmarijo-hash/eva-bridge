# Project 4 — Spiral cycle 263: restore recovery regression test discovery

Cycle 262 added a recovery-path regression method after the module's `if __name__ == "__main__":` guard and indented it as part of that guard suite. When the test module is imported by unittest discovery, the guard is false and the method is never defined; the passing CI run therefore did not exercise the new recovery-path cases.

This cycle moves the complete test method back inside `ActivationConsumerTests`, before the module guard. No production code is changed.

Validation required on this exact head:
- Run the focused test module and verify the recovery regression appears in the discovered test list and executes both subtests.
- Run the full Project 4 unit suite on Python 3.10–3.14.
- Run Windows unit tests and PowerShell validation.
- Inspect the final source placement and test count; a green suite without evidence that the regression was collected is insufficient.

Test-only correction. No production runtime, Bridge dispatch, ActivationConsumer behavior, scheduler, desktop automation, Chrome/UIA interaction, focus, typing, Enter, navigation, message send, SQLite or Ollama changed. No live Bridge task is submitted. No new dependencies, secrets or paid services. Draft/unmerged; stacked on Spiral cycle 262, not `main`.
