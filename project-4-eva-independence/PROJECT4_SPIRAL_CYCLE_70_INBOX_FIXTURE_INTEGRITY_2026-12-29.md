# Projekt 4 — Spiralni ciklus 70: integritet regresijskih fixturea

Datum: 2026-12-29 (Europe/Zagreb)
Polazna točka: PR #138 / ciklus 69, nakon popravka inbox target-existence fixturea.

## 1. Neovisni nalaz

Neovisni pregled cijelog `test_local_bridge.py` pronašao je još četiri lažno pozitivna regresijska fixturea. Njihovi mock Git listingi sadržavali su doslovni `\\n` umjesto stvarnog newline separatora. Budući da `Relay.import_gpt_responses` koristi `splitlines()`, ti testovi nisu ulazili u putanju koju su trebali štititi:
- nedostupna junction metadata provjera postojećeg processed targeta;
- odbijanje junctioniranog pretka inbox putanje;
- odbijanje symlink-anog pretka inbox putanje;
- odbijanje response receipt-a s nedostajućim ili neispravnim `thread_id`.

## 2. Izolirana promjena

- Ispravljena su sva četiri Git listing fixturea.
- Dodane su izričite provjere da su ciljane junction/symlink probe i dohvat neispravnog receipt-a stvarno dosegnuti.
- Produkcijski Bridge kod, parseri, instaleri, konfiguracija i stabilna aktivacija nisu mijenjani.
- Dodan je samo branch-specific CI trigger i ova ciklusna evidencija.

## 3. Granice

- Naslagano na PR #138 / ciklus 69.
- Testovi koriste sintetički filesystem i mock Git; ne dokazuju race-free sandbox ni Lenovo runtime.
- Bez promjena na `main`, bez mergea, tajni, novih ovisnosti, plaćenih servisa ili financijskih aktivnosti.

## 4. Verifikacija

- Prethodni code/test head `8b7d519c573d5ae27f2b2805ba2f18e01a4dee74` prošao je GitHub Actions runove [52419356958](https://github.com/limovmarijo-hash/eva-bridge/actions/runs/52419356958) i [52419375227](https://github.com/limovmarijo-hash/eva-bridge/actions/runs/52419375227), **SUCCESS, 6/6 jobs**.
- Dodatna četvrta fixture korekcija i provjera receipt validationa dodane su u code/test head `18be3ce3cb0ae6b30442fb881950b2176c4e5da6`.
- Završni exact PR head `e12e2f72fdb738abd4a97e38c74bc9c290aea6ac`: GitHub Actions run [52419620483](https://github.com/limovmarijo-hash/eva-bridge/actions/runs/52419620483) **SUCCESS, 6/6 jobs** — Python 3.10–3.14 i Windows PowerShell.
- Lokalni Lenovo runtime nije testiran.
- Lokalni Lenovo runtime nije testiran.

**Status:** Draft razvojna grana; no merge to main.
