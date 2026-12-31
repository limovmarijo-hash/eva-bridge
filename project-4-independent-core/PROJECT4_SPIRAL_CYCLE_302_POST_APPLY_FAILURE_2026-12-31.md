# Projekt 4 — Spiralni sustav napretka Eve, ciklus 302

Datum: 2026-12-31 (Europe/Zagreb)

Polazna grana: `spiral/project4-cycle300-correct-newline-fixtures-cycle301-2026-12-31` (Spiral ciklus 301, PR #649).

## 1. Cilj ciklusa
Provjeriti različit neuspjeh od prethodnih ciklusa: naredba `git stash apply --index` uspješno vrati radni direktorij i indeks, ali wrapper nakon uspješnog izvršenja prijavi pogrešku.

## 2. Regresijski scenarij
U privremenom lokalnom i bare Git repozitoriju postoje dva nepovezana prethodna stasha te staged, unstaged i untracked promjene. Prvi push receipt-a kontrolirano ne uspije. Recovery stash se stvori i rebase uspije. Test zatim izvrši stvarni `stash apply --index`, nakon čega wrapper prijavi RuntimeError.

Prihvatni kriteriji:
- recovery stash ostaje dostupan nakon wrapper pogreške;
- oba prethodna stasha zadržavaju identitet, redoslijed i sadržaj;
- staged, unstaged i untracked rad vraćen je u izvorno stanje;
- lokalni receipt commit postoji;
- udaljeni receipt nije lažno označen kao objavljen;
- sve se odvija isključivo u privremenim testnim repozitorijima.

## 3. Granice
Test-only; produkcijski kod nije mijenjan. Bez stvarne aktivacije, Bridge dispatcha, schedulera, Chrome/UIA, SQLite, Ollama, stabilnog lokalnog runtimea, vjerodajnica, plaćenih servisa ili novih ovisnosti.

## 4. Provjera
Exact-head CI pokreće puni consumer test suite i kompilaciju na Pythonu 3.10–3.14 te Windowsu. Ciklus ostaje Draft i nespojen, naslonjen na ciklus 301 (#649), ne na main. Nema mergea u main.
