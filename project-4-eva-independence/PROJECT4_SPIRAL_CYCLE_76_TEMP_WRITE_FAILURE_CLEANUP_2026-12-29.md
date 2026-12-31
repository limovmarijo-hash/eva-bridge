# Projekt 4 — Spiralni sustav napretka Eve, ciklus 76

## Neovisni nalaz
Ciklusi 72–75 zasebno pokrivaju neuspjeh fsync-a, atomskog objavljivanja, fdopen-a i zatvaranja privremene datoteke. Pregled postojeće putanje `Relay.import_gpt_responses` pokazao je da je sljedeća izolirana granica koju vrijedi izravno testirati neuspjeh `write()` tijekom serijalizacije, nakon stvaranja privremene datoteke, ali prije fsync-a i objavljivanja.

## Izolirana promjena
- Dodan test s omotačem stvarnog privremenog file handlea koji simulira `OSError` pri prvom `write()`.
- Test provjerava da import vraća nulu, privremena datoteka je uklonjena, finalni inbox target nije stvoren i inbox ostaje prazan.
- Produkcijski Bridge kod nije mijenjan.

## Verifikacija
Čeka se CI za točan završni head. Uspjeh će se proglasiti tek nakon pregleda Python matrice, Windows testa i loga s izvođenjem novog regresijskog testa.

## Granice
Test-only, sintetički filesystem i mock Git. Ne dokazuje Lenovo runtime, lokalni Bridge dispatch ili race-free sandbox. Bez promjena instalera, konfiguracije, aktivacije, stabilnog runtimea ili `main`; bez tajni, novih ovisnosti, plaćenih servisa ili financijskih aktivnosti.
