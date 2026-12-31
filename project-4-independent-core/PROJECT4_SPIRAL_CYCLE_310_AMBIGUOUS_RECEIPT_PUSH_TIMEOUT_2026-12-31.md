# Slobodna Eva — Spiral cycle 310: ambiguous receipt push timeout

## Purpose

Verify idempotent recovery when publishing a local activation receipt times out after the remote may or may not have accepted the push.

## Regression

Use a temporary bare Git remote and relay repository with synthetic receipt data. Inject two outcomes for the first receipt push:

1. The push times out before the remote accepts it.
2. The real push succeeds, but the caller receives `subprocess.TimeoutExpired` as if the acknowledgement was lost.

For both outcomes, retry receipt publication. The retry must refresh the remote branch, detect and validate an already accepted receipt or publish the existing local receipt commit, and avoid creating a duplicate commit.

The test also keeps unrelated staged and untracked local work unchanged and confirms the remote branch contains exactly the baseline commit plus one receipt commit.

## Scope and safety

Test-only regression, cycle note, and CI coverage. Production behavior is unchanged. All repositories are temporary local/bare repositories and all receipt data is synthetic.

No live activation, Bridge dispatch, scheduler, Chrome/UIA, SQLite, Ollama, stable local runtime, credentials, paid services, new dependencies, or merge to `main`.

## Verification

Require the complete consumer unit suite and compilation on Python 3.10–3.14 and Windows. Keep this PR draft and unmerged until exact-head CI is green.
