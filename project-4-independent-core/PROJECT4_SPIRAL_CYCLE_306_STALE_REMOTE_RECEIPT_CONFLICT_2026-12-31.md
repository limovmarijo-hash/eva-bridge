# Projekt 4 — Spiralni sustav napretka Eve, ciklus 306

Datum: 2026-12-31 (Europe/Zagreb)

## Cilj
Spriječiti da zastarjeli remote-tracking ref sakrije već objavljen, konfliktan activation receipt.

## Spiralni regresijski scenarij
Relay najprije dohvaća postojeće stanje udaljene grane. Zatim se u drugom klonu objavi receipt za isti event ID, ali s drugim correlation ID-em, dok relay ima staged, unstaged i untracked lokalni rad. Bez osvježavanja remote-tracking refa relay može pogrešno zaključiti da receipt ne postoji, stvoriti lokalni commit i ući u neuspjelu rebase/recovery putanju.

## Promjena i prihvatni kriteriji
- prije provjere idempotencije/konflikta dohvatiti samo ciljanu udaljenu granu u remote-tracking ref;
- prepoznati konflikt kao `activation_receipt_conflict` prije pisanja lokalnog receipt-a;
- očuvati HEAD, index, worktree, untracked sadržaj i stash listu;
- potvrditi da je udaljeni receipt ostao nepromijenjen i da lokalni receipt nije stvoren.

## Granice
Test koristi samo privremene lokalne/bare repozitorije i sintetičke receipt podatke. Nema stvarne aktivacije, Bridge dispatcha, schedulera, Chrome/UIA, SQLite, Ollama, promjene stabilnog lokalnog runtimea, vjerodajnica, plaćenih servisa ili novih ovisnosti. Nema mergea na main. Draft PR je naslagan na Spiral ciklus 305.
