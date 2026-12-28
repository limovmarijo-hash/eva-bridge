# Projekt 4 — Spiralni sustav napretka Eve
## Ciklus 6: neovisna provjera CI-ja na točnom PR #35 headu

Datum: 2026-12-28 (Europe/Zagreb)
Radna grana: `research/project4-window-cleanup-url-guard-2026-12-28`
PR: #35 — Draft, otvoren, nespojen
Provjereni head: `b1700fd1ae9b779c845a0a8eef983266487d403d`

## 1. Polazna kontrolna točka
- Poznati dobar behavioral checkpoint za otvaranje, unos i slanje ostaje `bc7a9a0c5ef2dae058e377ca76f4a78a039a2d1c`.
- Checkpoint za uspješno slanje i cleanup ostaje `5ce95af39a097036c6c6e4aee155e6649125096`.
- Stabilna desetominutna aktivacija, Bridge, Consumer, Windows rasporedi i lokalna konfiguracija nisu mijenjani.
- Nije dostupan lokalni EVA Local Bridge ni Windows UI Automation u ovom izvršnom okruženju.

## 2. Spiralna provjera
Redoslijed ciklusa: provjera stanja → jedna konkretna slabost → izolirani napredak → testiranje → neovisna provjera.

Konkretna slabost iz prethodnog ciklusa ostaje runtime dokazivanje da Chrome na stvarnom Lenovo računalu izlaže adresnu traku kroz očekivani UI Automation `AutomationId=omnibox` i `ValuePattern`.

Izolirani napredak PR #35 zadržava fail-closed provjeru URL-a neposredno prije `WM_CLOSE`, provjeru HWND/foreground stanja i zabranu ponavljanja već poslane poruke nakon cleanup pogreške.

## 3. CI rezultat na točnom headu
GitHub Actions run: `52205410272`
Head SHA: `b1700fd1ae9b779c845a0a8eef983266487d403d`
Zaključak: **SUCCESS**.

Uspješno završeni poslovi:
- Python unit-test matrica: 3.10, 3.11, 3.12, 3.13 i 3.14.
- PowerShell sintaksa: PowerShell 7 i Windows PowerShell 5.1.
- CLI sintaksa i odgovarajući testni koraci.

Ovaj rezultat odnosi se na točno navedeni head. Raniji neuspjeli CI pokušaji ostaju sačuvani kao povijest i nisu prikazani kao uspješni.

## 4. Što nije dokazano
- Nije izvršena lokalna instalacija staging promjene.
- Nije provjeren stvarni Chrome UIA AutomationId ni ValuePattern na Lenovo računalu.
- Nisu testirani ChatGPT URL, ne-ChatGPT URL, nedostupna/višestruka kontrola ni ponašanje cleanup-a u stvarnoj Windows sesiji.
- CI uspjeh ne dokazuje lokalnu kompatibilnost ni runtime sigurnost.

## 5. Odluka i sljedeći gate
- PR #34 i PR #35 ostaju Draft i nespojeni.
- Ne mijenjati `main`, stabilni Bridge, Consumer, desetominutnu aktivaciju, Windows rasporede, baze, modele ili Chrome prozore.
- Ne pokretati instalacijske skripte iz ove sesije.
- Sljedeći tehnički gate ostaje nadzirani staging test na stvarnoj Windows sesiji uz dokazivanje URL čitanja, fail-closed ponašanja, očuvanja foreground prozora i neponavljanja već poslane poruke.

**Status ciklusa 6:** CI na točnom PR #35 headu potvrđeno je uspješan. Lokalna kompatibilnost i sigurno runtime ponašanje ostaju NEPROVJERENI. Jedini odobreni operativni baseline ostaje poznati dobar postupak; stabilna desetominutna aktivacija nije dirana.
