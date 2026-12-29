# Projekt 4 — Spiralni sustav napretka Eve, ciklus 126

Datum: 2026-12-29
Polazna točka: PR #310 / ciklus 125.

## Izolirana granica

Ciklus 124 provjerava da sekundarni neuspjeh zatvaranja Linux directory descriptora ne prikrije primarnu pogrešku neuspjele objave. Ciklus 125 provjerava suprotnu granu: `linkat` uspije objaviti odgovor, ali zatvaranje directory descriptora nakon toga podigne običnu iznimku. Ciklus 126 izolira procesne kontrolne iznimke (`KeyboardInterrupt`, `SystemExit`, `GeneratorExit`) na istoj uspješnoj grani objave.

## Regresijski test

- Koristi stvarni Linux `O_TMPFILE` i nepostojeće odredište.
- Objavi poznati payload.
- U ciklusu 125 potvrđeni RuntimeError nakon što se stvarni directory descriptor zatvori.
- U ovom ciklusu ubrizgava svaku od triju procesnih kontrolnih iznimaka nakon uspješnog `linkat` poziva.
- Zahtijeva propagiranje close iznimke i očuvanje već objavljenog cilja.
- Neovisno potvrđuje da je odredišna datoteka ipak objavljena, da bajtovi odgovaraju izvornom payloadu i da je `temporary.published` istinit.
- Zatvara preostali privremeni descriptor kroz postojeći cleanup put.
- Za svaku procesnu kontrolnu iznimku neovisno provjerava da ciljna datoteka već postoji, sadrži točne bajtove i da je `temporary.published` istinit.

Ovo je test-only ciklus. Produkcijski kod nije mijenjan; cilj je dokumentirati i zaštititi razliku između neuspješne objave i uspješne objave nakon koje je cleanup prijavio pogrešku.

## Verifikacija

Zahtijevati Linux response-temp testove, portable-core Python 3.10–3.14, Windows response-temp testove i PowerShell provjere. Bez mergea u `main`, bez Lenovo deploya ili izmjena stabilnog Bridgea/aktivacije/Task Schedulera/baze/modela, bez tajni, plaćenih servisa ili novih ovisnosti. Draft only.
