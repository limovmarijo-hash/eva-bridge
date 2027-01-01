# Projekt 4 — Spiralni sustav napretka Eve, ciklus 295

Datum: 2026-12-31 (Europe/Zagreb)
Polazni commit: `7b1f38cbf3129555d4f61fc9cb6446384d6e46a0` (PR #635, ciklus 294)
Radna grana: `spiral/project4-cycle294-preexisting-stash-cycle295-2026-12-31`

## 1. Cilj ciklusa
Provjeriti da retry objave receipt-a ne dira postojeći stash koji je postojao prije retryja. Ciklus 294 već pokriva slučaj u kojem `stash drop` ne uspije nakon uspješnog vraćanja novog stasha. Ovaj ciklus pokriva odabir i uklanjanje isključivo novostvorenog stasha kada već postoji stariji, nepovezani stash.

## 2. Regresijski test
Test stvara privremeni lokalni i bare Git repozitorij. Najprije stvara i sprema prethodni stash, zatim priprema staged i untracked rad za receipt retry. Prvi push se kontrolirano odbija; rebase i vraćanje novog stasha uspijevaju, a drugi push prolazi.

Prihvatni kriteriji:
- prethodno postojeći stash ostaje netaknut i zadržava isti SHA;
- staged i untracked promjene vraćene su u izvorno stanje indeksa/radnog stabla;
- novostvoreni stash je uklonjen nakon uspješnog vraćanja;
- receipt je objavljen na udaljenu testnu granu;
- test koristi samo privremene repozitorije i sintetičke podatke.

## 3. Granice
Test-only. Nema promjena produkcijskog koda. Nema stvarne aktivacije, Bridge dispatcha, schedulera, Chrome/UIA automatizacije, SQLite, Ollama, stabilnog lokalnog runtimea, vjerodajnica, plaćenih servisa ili ovisnosti.

## 4. Provjera
Exact-head CI pokreće puni consumer test suite i kompilaciju na Pythonu 3.10–3.14 te Windowsu. Ciklus ostaje Draft i nespojen; temelji se na ciklusu 294 (#635), ne na `main`. Nema mergea u `main`.
