# Projekt 4 — Spiralni sustav napretka Eve, ciklus 300

Datum: 2026-12-31 (Europe/Zagreb)

Polazni commit: `477c0fb767c043ddfa49366684367e1c65368214` (PR #645, ciklus 299).
Radna grana: `spiral/project4-cycle299-post-stash-failure-cycle300-2026-12-31`.

## 1. Cilj ciklusa
Provjeriti drukčiji trenutak neuspjeha recovery stasha: Git naredba uspješno stvori stash i očuva rad, ali wrapper prijavi pogrešku nakon izvršenja naredbe. To je različit slučaj od ciklusa 299, u kojem se naredba odbija prije stvaranja stasha.

## 2. Regresijski test
Privremeni lokalni i bare Git repozitorij sadrži dva nepovezana prethodno postojeća stasha te staged, unstaged i untracked promjene. Prvi push receipt-a kontrolirano se odbija. Recovery `git stash push` zatim se stvarno izvršava, ali testni wrapper nakon uspješnog završetka prijavljuje RuntimeError.

Prihvatni kriteriji:
- novostvoreni recovery stash ostaje dostupan i sadrži sav staged, unstaged i untracked rad;
- oba prethodna stash SHA-a ostaju na istim mjestima i s nepromijenjenim sadržajem;
- radni direktorij nakon uspješnog stashiranja je čist;
- lokalni receipt commit postoji;
- udaljeni receipt nije lažno označen kao objavljen;
- sve se odvija isključivo u privremenim testnim repozitorijima.

## 3. Granice
Test-only; produkcijski kod nije mijenjan. Nema stvarne aktivacije, Bridge dispatcha, schedulera, Chrome/UIA, SQLite, Ollama, stabilnog lokalnog runtimea, vjerodajnica, plaćenih servisa ili novih ovisnosti.

## 4. Provjera
Exact-head CI pokreće puni consumer test suite i kompilaciju na Pythonu 3.10–3.14 te Windowsu. Ciklus ostaje Draft i nespojen, naslonjen na ciklus 299 (#645), ne na main. Nema mergea u main.
