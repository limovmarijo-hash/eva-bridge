# Projekt 4 — Spiralni ciklus 327: odbijanje zastarjelog sadržaja receipt-a u HEAD

Datum: 2027-01-01

## Nalaz

Ciklus 324 provjerio je da uspješan no-op `git add` ne smije dopustiti objavu bez potvrđenog receipt-a. Ciklus 325 provjerio je potvrdu sadržaja commita, a ciklus 326 dvosmisleni timeout tijekom te provjere.

Preostala zasebna grana je slučaj u kojem `git show HEAD:<receipt>` uspješno vrati postojeći receipt, ali bajtovi nisu jednaki novom očekivanom receipt-u. Kod mora odbiti taj sadržaj prije push-a.

## Regresija

Privremeni lokalni/bare Git test:
- remote grana sadrži samo baseline;
- lokalni HEAD sadrži stariji receipt istog event ID-a, ali ga remote još nema;
- ciljna receipt datoteka se zamijeni novim sadržajem;
- simulirani `git add` vrati uspjeh bez staging promjene;
- stvarni `git diff --cached --quiet` potvrdi da nema staged delta;
- stvarni `git show HEAD:<receipt>` vrati stare bajtove.

Očekuje se `activation_receipt_stage_failed`, bez commit-a i push-a; HEAD i remote-tracking ref ostaju nepromijenjeni.

## Opseg i sigurnost

Test-only. Nema promjene produkcijskog ponašanja, aktivacije, Bridgea, schedulera, Chrome/UIA, SQLite, Ollama, stabilnog lokalnog runtimea, vjerodajnica, plaćenih usluga ili ovisnosti. Test koristi samo privremene lokalne repozitorije i sintetičke receipt-e.

## Verifikacija

Zahtijeva se točan-head CI na Pythonu 3.10–3.14 i Windowsu, uključujući regresije ciklusa 324–327.

Draft/nespojen; naslonjen na Spiral ciklus 326 (#695), ne na main. Bez mergea u main.
