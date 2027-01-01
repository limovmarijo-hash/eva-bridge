# Projekt 4 — Spiralni ciklus 328: neuspješno čitanje receipt-a iz HEAD

Datum: 2027-01-01

## Nalaz

Ciklus 327 provjerio je da uspješan `git show HEAD:<receipt>` koji vrati zastarjele bajtove mora biti odbijen. Zasebna grana ostaje kada `git show` ne uspije i vrati nenulti status.

## Regresija

Test koristi privremeni lokalni i bare Git repozitorij:
- udaljena grana sadrži samo baseline;
- receipt još ne postoji u HEAD-u;
- simulirani `git add` vrati uspjeh bez staging promjene;
- stvarni `git diff --cached --quiet` potvrdi da nema staged promjene;
- `git show HEAD:<receipt>` simulirano završava nenultim statusom.

Očekuje se `activation_receipt_stage_failed`, bez commit-a i push-a, uz očuvanje HEAD-a, remote-tracking refa i lokalnog receipt sadržaja. Normalni retry zatim mora napraviti točno jedan receipt commit i jedan push te uskladiti lokalni HEAD s udaljenom granom.

## Opseg i sigurnost

Test-only. Nema promjene produkcijskog ponašanja, aktivacije, Bridgea, schedulera, Chrome/UIA, SQLite, Ollama, stabilnog lokalnog runtimea, vjerodajnica, plaćenih usluga ili ovisnosti. Koriste se samo privremeni lokalni/bare repozitoriji i sintetički receipt.

## Verifikacija

Zahtijeva se točan-head CI na Pythonu 3.10–3.14 i Windowsu, uključujući receipt regresije ciklusa 324–328.

Draft/nespojen; naslonjen na Spiral ciklus 327 (#698), ne na main. Bez mergea u main.
