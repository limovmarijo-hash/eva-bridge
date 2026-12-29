# Projekt 4 — Spiralni ciklus 70: integritet regresijskih fixturea

Datum: 2026-12-29 (Europe/Zagreb)
Polazna točka: PR #138 / ciklus 69, nakon popravka inbox target-existence fixturea.

## 1. Neovisni nalaz

Neovisni pregled cijelog `test_local_bridge.py` pronašao je još tri lažno pozitivna regresijska fixturea. Njihovi mock Git listingi sadržavali su doslovni `\\n` umjesto stvarnog newline separatora. Budući da `Relay.import_gpt_responses` koristi `splitlines()`, ti testovi nisu ulazili u putanju koju su trebali štititi:
- nedostupna junction metadata provjera postojećeg processed targeta;
- odbijanje junctioniranog pretka inbox putanje;
- odbijanje symlink-anog pretka inbox putanje.

## 2. Izolirana promjena

- Ispravljena su sva tri Git listing fixturea.
- Dodane su izričite provjere da su ciljane junction/symlink probe stvarno dosegnute.
- Produkcijski Bridge kod, parseri, instaleri, konfiguracija i stabilna aktivacija nisu mijenjani.
- Dodan je samo branch-specific CI trigger i ova ciklusna evidencija.

## 3. Granice

- Naslagano na PR #138 / ciklus 69.
- Testovi koriste sintetički filesystem i mock Git; ne dokazuju race-free sandbox ni Lenovo runtime.
- Bez promjena na `main`, bez mergea, tajni, novih ovisnosti, plaćenih servisa ili financijskih aktivnosti.

## 4. Verifikacija

- Code/test head `8b7d519c573d5ae27f2b2805ba2f18e01a4dee74`: GitHub Actions run [52419356958](https://github.com/limovmarijo-hash/eva-bridge/actions/runs/52419356958) i PR run [52419375227](https://github.com/limovmarijo-hash/eva-bridge/actions/runs/52419375227) završili su **SUCCESS, 6/6 jobs** — Python 3.10–3.14 i Windows PowerShell.
- Ovaj završni dokumentacijski commit ne mijenja izvršni kod ni testove; njegov exact-head CI treba potvrditi prije konačne evidencije.
- Lokalni Lenovo runtime nije testiran.

**Status:** Draft razvojna grana; no merge to main.
