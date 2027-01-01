# Projekt 4 — Spiralni sustav napretka Eve, ciklus 304

Datum: 2026-12-31 (Europe/Zagreb)

## Cilj
Provjeriti idempotentnost objave receipt-a kada udaljena grana već sadrži identičan receipt, uz istodobno očuvanje nepovezanog lokalnog rada.

## Regresijski scenarij
U privremenom lokalnom i bare Git repozitoriju objaviti sintetički receipt. Zatim izmijeniti i stageati nepovezanu praćenu datoteku te dodati untracked datoteku. Ponoviti `_publish_receipt` s istim receipt-om i provjeriti da su lokalni HEAD, staged/unstaged/untracked sadržaj, stash popis i udaljeni commit nepromijenjeni.

## Prihvatni kriteriji
- ponovljena objava završava bez duplikatnog commita ili push-a;
- postojeći udaljeni receipt ostaje identičan;
- sve lokalne nepovezane promjene ostaju netaknute;
- ne stvara se niti uklanja stash;
- test koristi samo privremene repozitorije i sintetičke podatke.

## Granice
Nema stvarne aktivacije, Bridge dispatcha, schedulera, Chrome/UIA, SQLite, Ollama, promjene stabilnog lokalnog runtimea, vjerodajnica, plaćenih servisa ili novih ovisnosti. Produkcijski kod nije mijenjan. Draft/unmerged; bez mergea na main.
