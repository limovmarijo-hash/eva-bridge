# Projekt 4 — Spiralni sustav napretka Eve, ciklus 294

Datum: 2026-12-31 (Europe/Zagreb)  
Polazni commit: \`53e36c22e4e2dddadc231e7f89a60af0a0ae3726\` (PR #633, ciklus 293)  
Radna grana: \`spiral/project4-cycle293-stash-drop-failure-cycle294-2026-12-31\`

## 1. Cilj ciklusa

Ciklus 293 pokriva neuspjeh \`stash apply\` i potvrđuje da recovery stash ostaje sačuvan. Ciklus 294 pokriva sljedeću granicu: \`stash apply --index\` uspije i vrati staged/untracked rad, ali naknadni \`stash drop\` ne uspije.

## 2. Regresijski test

U privremenom lokalnom/bare Git paru test priprema staged novu datoteku i untracked datoteku. Prvi receipt push se odbija, rebase uspije, stash apply uspije, a stash drop se kontrolirano prekida.

Prihvatni kriteriji:
- cleanup-failure iznimka propagira se;
- originalni stash ostaje dostupan;
- staged i untracked promjene vraćene su u radno stablo s izvornim stanjem indeksa;
- lokalni receipt commit postoji;
- receipt nije objavljen na remote grani.

## 3. Granice

Test-only. Nema promjena produkcijskog koda. Nema stvarne aktivacije, Bridge dispatcha, schedulera, Chrome/UIA automatizacije, SQLite, Ollama, stabilnog lokalnog runtimea, vjerodajnica, plaćenih servisa ili ovisnosti. Koriste se samo privremeni repozitoriji i sintetički receipt.

## 4. Provjera

Exact-head CI pokreće puni consumer test suite i kompilaciju na Pythonu 3.10–3.14 te Windowsu. Ciklus ostaje Draft i nespojen; temelji se na ciklusu 293 (#633), ne na \`main\`. Nema mergea u \`main\`.
