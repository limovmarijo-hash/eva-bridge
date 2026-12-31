# Projekt 4 — Spiralni sustav napretka Eve, ciklus 303

Datum: 2026-12-31 (Europe/Zagreb)

Polazna grana: `spiral/project4-cycle301-post-apply-wrapper-failure-cycle302-2026-12-31` (Spiralni ciklus 302, PR #650).

## Cilj
Provjeriti oporavak u sljedećem pokušaju nakon stanja iz ciklusa 302: lokalni receipt commit postoji, udaljena grana još nema receipt, radni direktorij i indeks su vraćeni, a recovery stash je namjerno zadržan.

## Regresijski scenarij
U privremenom bare/local Git paru test prvo pripremi lokalni receipt commit i nepovezane staged, unstaged i untracked promjene. Promjene se pohrane u recovery stash i vrate naredbom `git stash apply --index`, bez uklanjanja stasha. Zatim se pokrene novi `_publish_receipt` pokušaj u kojem push uspije.

Prihvatni kriteriji:
- udaljena grana sada sadrži receipt;
- postojeći recovery stash zadržava isti Git objektni identitet i sadržaj;
- staged, unstaged i untracked promjene ostaju nepromijenjene;
- novi pokušaj ne uklanja prethodni recovery stash;
- sve Git operacije odvijaju se samo u privremenim testnim repozitorijima.

## Granice
Test-only; produkcijski kod nije mijenjan. Bez stvarne aktivacije, Bridge dispatcha, schedulera, Chrome/UIA, SQLite, Ollama, stabilnog lokalnog runtimea, vjerodajnica, plaćenih servisa ili novih ovisnosti. Nema mergea u main.
