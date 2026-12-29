# Projekt 4 — Spiralni sustav napretka Eve, ciklus 68

Datum: 2026-12-29 (Europe/Zagreb)
Polazna točka: PR #136 / ciklus 67, processed receipt target symlink metadata regression.

## 1. Neovisni nalaz

Ciklus 67 pokrio je PermissionError iz Path.is_symlink() za postojeći processed/<event_id>.json cilj. Nakon symlink/junction preflighta, import poziva i processed_target.exists() prije čitanja udaljenog receipt sadržaja. Nedostajala je izravna regresija za nedostupnu metadata/existence provjeru tog istog leaf cilja.

## 2. Izolirana promjena

- Dodati sintetički test u kojem Path.exists() baca PermissionError samo za postojeći processed receipt cilj.
- Delegirati provjere svih ostalih putanja izvornoj implementaciji.
- Potvrditi da import staje nakon početnog read-only git ls-tree, prije čitanja receipt sadržaja.
- Potvrditi da postojeća processed datoteka ostaje nepromijenjena i da novi inbox receipt nije stvoren.
- Samo test i ciklusna dokumentacija; bez produkcijskog Bridge koda, instalera, aktivacije ili stabilnog runtimea.

## 3. Granice

- Naslagano na PR #136 / Spiralni ciklus 67.
- Sintetička filesystem regresija; ne dokazuje race-free sandbox ni Lenovo runtime.
- Bez promjena na main, bez mergea, bez tajni, plaćenih servisa, novih ovisnosti ili financijskih aktivnosti.

## 4. Verifikacija

- Hosted CI treba potvrditi točan završni head kroz Python 3.10–3.14 i Windows PowerShell provjere.
- Do završetka exact-head CI-ja promjena ostaje kandidatna, ne potvrđena.
- Lokalni Lenovo runtime nije testiran.

**Status:** Draft razvojna grana; no merge to main.
