# Projekt 4 — Spiralni sustav napretka Eve, ciklus 65

Datum: 2026-12-29 (Europe/Zagreb)
Polazna točka: ciklus 64 / PR #132, head `3d66a29a4dbe188a188224a8a2c6e3c0d2800314`
Radna grana: `research/project4-inbox-junction-probe-fail-closed-cycle65-2026-12-29`

## 1. Neovisni nalaz

Ciklus 64 dodao je fail-closed regresiju za GPT response inbox kada `Path.is_symlink()` na postojećem pretku baca `PermissionError`. Ciklusi 61/62 pokrili su junction predake za inbox/outbox, a ciklus 62 pokrio je i nedostupnu junction metadata provjeru za outbox. Nedostajala je izravna simetrična regresija za GPT response inbox kada `Path.is_junction()` baca `PermissionError`.

## 2. Izolirana promjena

Dodana je jedna testna regresija u `tests/test_local_bridge.py` koja:
- koristi sintetički Git tree s event/activation parom;
- simulira `PermissionError` samo za junction metadata probe postojećeg relay pretka;
- potvrđuje da `import_gpt_responses` vraća 0 prije čitanja receipt sadržaja;
- potvrđuje da je obavljen samo početni read-only `git ls-tree`;
- potvrđuje da inbox direktorij nije stvoren.

Nema promjene produkcijskog Bridge koda, parsera, receipt protokola, instalera, rasporeda aktivacije ili stabilnog runtimea.

## 3. Granice

- Naslagano na PR #132 / ciklus 64.
- Samo jedna sintetička testna regresija i ova evidencija ciklusa.
- Bez promjena na `main`, bez mergea i bez promjene stabilnog runtimea.
- Bez tajni, novih ovisnosti, plaćenih servisa ili financijskih aktivnosti.
- Test ne dokazuje race-free filesystem sandbox niti stvarni Lenovo runtime.

## 4. Verifikacija

- Polazni ciklus 64 head: `3d66a29a4dbe188a188224a8a2c6e3c0d2800314`.
- Test commit nakon korekcije fixture newlinea: `1ade96c3a0a9f452c23f693aca2800094ce5b785`.
- Potrebno je potvrditi exact-head hosted CI prije označavanja ciklusa uspješnim.
- Ciklus 64 exact-head run `52409382651`: **SUCCESS, 6/6 poslova** (Python 3.10–3.14 i PowerShell syntax).

**Status:** Draft razvojna grana; čeka exact-head hosted CI. Keep Draft. No merge to `main`.
