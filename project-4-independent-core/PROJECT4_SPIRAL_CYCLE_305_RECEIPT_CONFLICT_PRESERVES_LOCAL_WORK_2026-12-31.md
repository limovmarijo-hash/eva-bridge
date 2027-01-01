# Projekt 4 — Spiralni sustav napretka Eve, ciklus 305

Datum: 2026-12-31 (Europe/Zagreb)

## Cilj
Provjeriti da konflikt već objavljenog receipt-a ne oštećuje nepovezani lokalni rad.

## Spiralni regresijski scenarij
U privremenom lokalnom i bare Git repozitoriju objaviti sintetički receipt. Zatim pripremiti staged, unstaged i untracked lokalne promjene. Ponovno pozvati objavu s istim event ID-em, ali različitim correlation ID-em. Očekivati precizno odbijanje `activation_receipt_conflict` te dokazati da su lokalni status/index/worktree, HEAD, stash popis i udaljeni receipt ostali nepromijenjeni.

## Prihvatni kriteriji
- konflikt je odbijen bez novog commita ili push-a;
- staged, unstaged i untracked rad ostaje identičan;
- ne stvara se niti uklanja stash;
- udaljeni receipt ostaje nepromijenjen;
- test koristi samo privremene repozitorije i sintetičke podatke.

## Granice
Nema stvarne aktivacije, Bridge dispatcha, schedulera, Chrome/UIA, SQLite, Ollama, promjene stabilnog lokalnog runtimea, vjerodajnica, plaćenih servisa ili novih ovisnosti. Produkcijski kod nije mijenjan. Draft/unmerged; bez mergea na main.
