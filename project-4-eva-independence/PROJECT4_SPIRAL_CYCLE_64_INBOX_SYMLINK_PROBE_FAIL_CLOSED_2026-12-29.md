# Projekt 4 — Spiralni sustav napretka Eve, ciklus 64

Datum: 2026-12-29 (Europe/Zagreb)
Polazna točka: ciklus 63 / PR #131, head `e8cf0c47524de7f7376a36539ae50ba541f051a1`
Radna grana: `research/project4-inbox-symlink-probe-fail-closed-cycle64-2026-12-29`

## 1. Neovisni nalaz

Ciklus 63 dodao je regresiju da `flush_handoff_outbox` odbija outbox ako `Path.is_symlink()` ne može provjeriti postojeći predak i baca `PermissionError`. Isti zajednički `reject_linked_path_components` helper koristi i `import_gpt_responses`, ali simetrični slučaj za GPT response inbox nije imao izravnu regresiju.

## 2. Izolirana promjena

Dodana je jedna testna regresija koja:
- simulira `PermissionError` iz `Path.is_symlink()` na postojećem pretku response inbox putanje;
- poziva `import_gpt_responses` s jednim sintetičkim response receipt identifikatorom;
- potvrđuje da se import zaustavlja prije čitanja receipt sadržaja i prije stvaranja inbox direktorija/datoteke;
- potvrđuje da je izvršen samo početni read-only Git tree listing.

Nema promjene produkcijskog Bridge koda, parsera, receipt protokola, instalera, rasporeda aktivacije ili stabilnog runtimea.

## 3. Granice

- Naslagano na PR #131 / ciklus 63.
- Samo sintetički test i ova evidencija ciklusa.
- Bez promjena na `main`, bez mergea i bez promjene stabilnog runtimea.
- Bez tajni, novih ovisnosti, plaćenih servisa ili financijskih aktivnosti.
- Test simulira nedostupnost metadata probe; ne dokazuje race-free filesystem sandbox niti stvarni Lenovo runtime.

## 4. Verifikacija

- Polazni head ciklusa 63: `e8cf0c47524de7f7376a36539ae50ba541f051a1`.
- Testna izmjena commit: `10edd710f06d9b7ae0d9a667f909b6e1b47b41f8`.
- Exact-head CI tek treba pokrenuti i potvrditi.
- Ciklus 63 prije ove izmjene: GitHub Actions run `52408154232`, **SUCCESS, 6/6 poslova**, uključujući Python 3.10–3.14 i Windows PowerShell provjere.
- Ciklus 64 nije verificiran dok novi exact-head workflow ne završi uspješno.

**Status:** Draft razvojna grana; čeka exact-head hosted CI. Keep Draft. No merge to `main`.
