# Projekt 4 — Slobodna Eva: Linux descriptor post-close process-control regression (Spiralni ciklus 129)

Test-only follow-up to Spiral cycle 128. Cycle 128 covers `KeyboardInterrupt`, `SystemExit`, and `GeneratorExit` raised before the real temporary-descriptor `os.close(fd)`. This cycle covers the adjacent boundary where the real close succeeds and a process-control exception is raised immediately afterward.

For each exception, the Linux regression requires propagation, exactly one close attempt, closed-state bookkeeping, idempotent subsequent cleanup, and byte-identical published target contents. It also confirms the descriptor is no longer valid, preventing a test cleanup leak. Production code is unchanged.

The test is Linux-only because the relevant production path uses Linux `O_TMPFILE`. Windows continues to run the existing cross-platform test suite without claiming execution of this Linux-specific case.

No merge to `main`, no Lenovo deployment, no stable Bridge/activation/scheduler/database/model changes, no secrets, paid services, or new dependencies.
