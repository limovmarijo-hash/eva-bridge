# Projekt 4 — Spiralni sustav napretka Eve, ciklus 303

Datum: 2026-12-31 (Europe/Zagreb)

Polazna grana: `spiral/project4-cycle301-post-apply-wrapper-failure-cycle302-2026-12-31` (Spiralni ciklus 302, PR #650).

## Cilj
Ispraviti i provjeriti oporavak u sljedećem pokušaju nakon stanja iz ciklusa 302: lokalni receipt commit postoji, udaljena grana još nema receipt, radni direktorij i indeks su vraćeni, a recovery stash je namjerno zadržan.

## Pronađena slabost i ispravak
Globalna provjera `git diff --cached --quiet` pogrešno je tretirala nepovezane staged promjene kao promjenu receipt datoteke. Pri ponovnom pokušaju nakon ciklusa 302 to je izazvalo nepotreban `git commit --only` i pad jer receipt već postoji u lokalnom commitu. Provjera je sužena na receipt putanju pomoću `git diff --cached --quiet -- <receipt-path>`, čime se nepovezani staged rad ne miješa s odlukom o commit-u receipt-a.

## Regresijski scenarij
U privremenom bare/local Git paru test prvo pripremi lokalni receipt commit i nepovezane staged, unstaged i untracked promjene. Promjene se pohrane u recovery stash i vrate naredbom `git stash apply --index`, bez uklanjanja stasha. Zatim se pokrene novi `_publish_receipt` pokušaj u kojem push uspije.

Prihvatni kriteriji:
- udaljena grana sada sadrži receipt;
- postojeći recovery stash zadržava isti Git objektni identitet i sadržaj;
- staged, unstaged i untracked promjene ostaju nepromijenjene;
- novi pokušaj ne uklanja prethodni recovery stash;
- sve Git operacije odvijaju se samo u privremenim testnim repozitorijima.

## Granice
Minimalna produkcijska ispravka ograničena na staged-diff provjeru receipt putanje; regresijski test koristi isključivo privremene repozitorije i sintetičke receipt-e. Bez stvarne aktivacije, Bridge dispatcha, schedulera, Chrome/UIA, SQLite, Ollama, stabilnog lokalnog runtimea, vjerodajnica, plaćenih servisa ili novih ovisnosti. Nema mergea u main.
