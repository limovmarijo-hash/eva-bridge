# Projekt 4 — Spiralni sustav napretka Eve, ciklus 293

Datum: 2026-12-31 (Europe/Zagreb)  
Polazni commit: \`129a9ef2d1bb22a7f1a668289060fe35fc74cc2c\` (PR #631, ciklus 292)  
Radna grana: \`spiral/project4-cycle292-stash-mixed-work-cycle293-2026-12-31\`

## 1. Cilj ciklusa

Ciklus 292 dokazao je da se recovery stash zadržava kada \`stash apply\` ne uspije nakon uspješnog rebasea. Njegov failure-path test sadržavao je staged novu datoteku i untracked datoteku. Ciklus 293 proširuje isti failure-path na mješovito stanje indeksa i radnog stabla: staged izmjenu, staged brisanje, staged novu datoteku, unstaged izmjenu postojeće datoteke i untracked datoteku.

## 2. Regresijski test

Test koristi privremeni lokalni Git repozitorij i privremeni bare remote. Prvo se objavi sintetički baseline, zatim se pripremi pet različitih lokalnih promjena. Prvi push receipt-a namjerno se odbija, a \`stash apply\` se kontrolirano prekida.

Prihvatni kriteriji:
- iznimka restore-failure propagira se;
- točno jedan recovery stash ostaje sačuvan;
- stash patch sadrži svih pet vrsta promjena, uključujući sadržaj obrisane datoteke;
- lokalni receipt commit postoji;
- receipt nije objavljen na remote grani.

## 3. Granice

Test-only. Nema promjena produkcijskog koda. Nema stvarne aktivacije, Bridge dispatcha, schedulera, Chrome/UIA automatizacije, SQLite, Ollama, stabilnog lokalnog runtimea, vjerodajnica, plaćenih servisa ili ovisnosti. Koriste se samo privremeni repozitoriji i sintetički receipt.

## 4. Provjera

Exact-head CI pokreće puni consumer test suite i kompilaciju na Pythonu 3.10–3.14 te Windowsu. Ciklus ostaje Draft i nespojen; temelji se na ciklusu 292 (#631), ne na \`main\`. Nema mergea u \`main\`.

## 5. Sljedeća provjera

Ako CI prođe, sljedeći ciklus treba pregledati preostale recovery granice (posebno neuspjeh čišćenja nakon uspješno vraćenog stash-a) prije bilo kakve promjene produkcijskog koda ili lokalne instalacije.
