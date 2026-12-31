# Projekt 4 — Spiralni sustav napretka Eve, ciklus 127

Datum: 2026-12-29
Polazna točka: PR #311 / ciklus 126.

## Izolirana granica

Ciklus 126 pokriva procesne kontrolne iznimke pri zatvaranju Linux directory descriptora nakon što je stvarni close već uspio. Ovaj ciklus pokriva komplementarnu vremensku granicu: close podigne `KeyboardInterrupt`, `SystemExit` ili `GeneratorExit` prije nego što zatvori descriptor.

## Regresijski test

- Koristi stvarni Linux `O_TMPFILE` i objavu preko `linkat`.
- Ubrizgava svaku od triju procesnih kontrolnih iznimaka prije stvarnog zatvaranja directory descriptora.
- Zahtijeva propagiranje iznimke, točno jedan pokušaj zatvaranja, `temporary.published == True` i byte-identičan objavljeni cilj.
- Neovisno potvrđuje da descriptor ostaje valjan nakon neuspjelog close poziva, a zatim ga eksplicitno zatvara u cleanupu testa kako ne bi došlo do curenja resursa.
- Produkcijski kod ostaje nepromijenjen.

## Verifikacija

Zahtijevati Linux regresiju, portable-core Python 3.10–3.14, Windows response-temp testove i PowerShell provjere. Draft only; bez mergea u `main`, bez Lenovo deploya ili izmjena stabilnog Bridgea/aktivacije/Task Schedulera/baze/modela, bez tajni, plaćenih servisa ili novih ovisnosti.
