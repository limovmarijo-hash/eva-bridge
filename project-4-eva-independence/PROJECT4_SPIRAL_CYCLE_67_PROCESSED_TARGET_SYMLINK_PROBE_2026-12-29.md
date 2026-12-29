# Projekt 4 — Spiralni sustav napretka Eve, ciklus 67

Datum: 2026-12-29 (Europe/Zagreb)
Polazna točka: PR #135 / ciklus 66, processed receipt target junction metadata regression.

## 1. Neovisni nalaz

Ciklus 66 izravno je pokrio slučaj u kojem `Path.is_junction()` baca `PermissionError` za postojeći `processed/<event_id>.json` cilj. Isti cilj prolazi i zasebnu `Path.is_symlink()` provjeru; nedostajala je simetrična regresija za nedostupne symlink metapodatke na tom leafu.

## 2. Izolirana promjena

- Dodati sintetički test s postojećim regularnim processed receipt ciljem.
- Simulirati `PermissionError` samo za `Path.is_symlink()` na tom cilju, uz delegiranje svih ostalih putanja izvornoj implementaciji.
- Potvrditi da import staje nakon početnog read-only `git ls-tree`, prije čitanja udaljenog receipt sadržaja.
- Potvrditi da postojeća processed datoteka ostaje nepromijenjena i da novi inbox receipt nije stvoren.
- Isključivo test i dokumentacija; bez produkcijskog Bridge koda, instalera, aktivacije ili stabilnog runtimea.

## 3. Granice

- Naslagano na PR #135 / ciklus 66.
- Sintetička filesystem regresija; ne dokazuje race-free sandbox ni Lenovo runtime.
- Bez promjena na `main`, bez mergea, bez tajni, plaćenih servisa, novih ovisnosti ili financijskih aktivnosti.

## 4. Verifikacija

- Code/test exact head: `1ba1caeaf83940b31f8b119b5654f0589d9b8b28`.
- Code/test exact head `1ba1caeaf83940b31f8b119b5654f0589d9b8b28`: GitHub Actions run `52413631280` **SUCCESS, 6/6 jobs** — Python 3.10–3.14 and Windows.
- Evidence-only documentation head `821e3b1da4d8818f8c77bd7360cf08b5811b1a0d`: run `52413650842` **SUCCESS, 6/6 jobs** — all five Python versions and Windows PowerShell checks.
- Lokalni Lenovo runtime nije testiran.

**Status:** Draft razvojna grana; no merge to `main`.
