# Projekt 4 — Spiralni sustav napretka Eve, ciklus 128

Datum: 2026-12-29
Polazna točka: PR #313 / ciklus 127.

## Novo susjedno područje

Ciklus 127 pokriva Linux directory-descriptor close koji ne uspije prije stvarnog zatvaranja, nakon što je response već objavljen. Statički pregled cleanup puta pokazuje zasebnu granicu: zatvaranje vlastitog privremenog file descriptora u `cleanup()` može podići procesno-kontrolnu iznimku prije nego što se descriptor stvarno zatvori.

## Izolirana regresija

- Objaviti stvarnu Linux `O_TMPFILE` datoteku.
- Za `KeyboardInterrupt`, `SystemExit` i `GeneratorExit` ubrizgati iznimku prije stvarnog `os.close(fd)`.
- Zahtijevati propagiranje iznimke, točno jedan pokušaj zatvaranja, `temporary.closed == True`, `temporary.published == True` i byte-identičan objavljeni cilj.
- Test ne ponavlja close: potvrđuje da je descriptor i dalje valjan, a zatim ga eksplicitno zatvara u vlastitom cleanupu. To provjerava postojeću zaštitu od opasnog ponovnog zatvaranja numeričkog descriptora koji OS može ponovno dodijeliti.
- Produkcijski kod ostaje nepromijenjen.

## Verifikacija

Točan HEAD mora proći postojeće Project 4 portable-core Python 3.10–3.14, Linux response-temp, Windows response-temp i PowerShell provjere. Windows-specifični testovi moraju ostati očuvani.

## Zaštitne granice

Draft only. Bez mergea u `main`, bez Lenovo deploya ili izmjena stabilnog Bridgea/aktivacije/Task Schedulera/baze/modela, bez tajni, plaćenih servisa ili novih ovisnosti.

## Status

## Exact-head verification — code commit `3acd81ea289a7dbf0813463b10d7b75eee4e735f`

- Portable-core workflow run `52623785221`: all six jobs passed across Python 3.10–3.14 and PowerShell.
- The Linux logs explicitly confirm `test_process_control_cleanup_close_failure_before_close_preserves_published_target` passed.
- Initial-descriptor cleanup workflow run `52623785222`, native-handle cleanup workflow run `52623785193`, and native-handle process-control workflow run `52623785247` also passed all six jobs each, including Windows.
- The Windows job correctly skips the Linux-only O_TMPFILE regression; the Linux Python matrix executes it.

Test-only change; production code unchanged. Draft only; no merge to `main` or local deployment.
