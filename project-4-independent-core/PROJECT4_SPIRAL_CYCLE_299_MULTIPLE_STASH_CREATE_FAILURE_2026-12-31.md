# Projekt 4 — Spiralni sustav napretka Eve, ciklus 299

Datum: 2026-12-31 (Europe/Zagreb)

Polazni commit: `280809c71839046e8fe775967985124faac01b29` (PR #643, ciklus 298).
Radna grana: `spiral/project4-cycle298-multiple-stash-create-failure-cycle299-2026-12-31`.

## 1. Cilj ciklusa
Kombinirati dvije prethodno odvojeno provjerene zaštite: očuvanje više nepovezanih, unaprijed postojećih stash objekata i sigurno ponašanje kada izrada recovery stasha ne uspije tijekom retryja objave receipt-a.

## 2. Regresijski test
Privremeni lokalni i bare Git repozitorij dobiva dva prethodno postojeća stasha, zatim staged, unstaged i untracked promjene. Prvi push receipt-a kontrolirano se odbija, a izrada recovery stasha kontrolirano ne uspijeva.

Prihvatni kriteriji:
- oba prethodna stash SHA-a i njihov redoslijed ostaju nepromijenjeni;
- sadržaj oba stasha ostaje čitljiv i netaknut;
- staged, unstaged i untracked rad ostaje u izvornom stanju;
- lokalni receipt commit postoji;
- udaljeni receipt nije lažno označen kao objavljen;
- sve se odvija isključivo u privremenim testnim repozitorijima.

## 3. Granice
Test-only; produkcijski kod nije mijenjan. Nema stvarne aktivacije, Bridge dispatcha, schedulera, Chrome/UIA, SQLite, Ollama, stabilnog lokalnog runtimea, vjerodajnica, plaćenih servisa ili novih ovisnosti.

## 4. Provjera
Exact-head CI pokreće puni consumer test suite i kompilaciju na Pythonu 3.10–3.14 te Windowsu. Ciklus ostaje Draft i nespojen, naslonjen na ciklus 298 (#643), ne na main. Nema mergea u main.
