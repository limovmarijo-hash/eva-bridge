# Projekt 4 — Spiralni sustav napretka Eve
## Ciklus 7: neovisna provjera najnovijeg PR #35 head-a

Datum: 2026-12-28 (Europe/Zagreb)
Radna grana: `research/project4-window-cleanup-url-guard-2026-12-28`
PR: #35 — Draft, otvoren, nespojen
Provjereni head: `239974d6a826f22f83bc5eaf75ee3b07e0e30802`

## 1. Polazna kontrolna točka i zaštita
- Poznati dobar behavioral checkpoint za otvaranje, unos i slanje ostaje `bc7a9a0c5ef2dae058e377ca76f4a78a039a2d1c`.
- Checkpoint za uspješno slanje i cleanup ostaje `5ce95af39a097036c66c6e4aee155e6649125096`.
- Stabilna desetominutna aktivacija, Bridge, Consumer, Windows rasporedi, lokalne baze, modeli i konfiguracija nisu mijenjani.
- Nije pokrenut staging installer niti je izvršena lokalna instalacija.

## 2. Neovisna provjera aktualnog PR stanja
GitHub PR API potvrđuje da je PR #35 otvoren kao Draft, da cilja razvojnu granu PR #34 (`eva/chatgpt-window-reuse-cleanup-2026-12-27`) i da njegov aktualni head odgovara gore navedenom SHA.
GitHub Actions run: `52212897804`
Rezultat: **SUCCESS** na točnom head-u `239974d6a826f22f83bc5eaf75ee3b07e0e30802`.

Uspješno završeni poslovi:
- Python unit-test matrica: 3.10, 3.11, 3.12, 3.13 i 3.14.
- PowerShell sintaksa: PowerShell 7 i Windows PowerShell 5.1.
- CLI sintaksa u svim Python poslovima.

## 3. Ograničenja dokaza
CI potvrđuje automatizirane testove i parsiranje PowerShell skripti, ali ne potvrđuje ponašanje stvarnog Chrome UI Automation stabla na Lenovo računalu.
Još nije dokazano:
- da instalirani Chrome na toj Windows sesiji izlaže adresnu traku s očekivanim `AutomationId=omnibox`;
- da `ValuePattern` vraća trenutačni URL aktivne kartice;
- da nevaljani, nedostupni ili dvosmisleni URL uvijek preskače `WM_CLOSE` u stvarnom runtime-u;
- da se novi prozor i već poslana poruka očuvaju u svim lokalnim rubnim slučajevima.

## 4. Sljedeći gate i odluka
- PR #34 i #35 ostaju Draft i nespojeni.
- Ne mijenjati `main`, stabilni Bridge, Consumer, desetominutnu aktivaciju, Windows rasporede, lokalne baze, modele ili Chrome prozore.
- Ne pokretati instalacijske skripte iz ovog okruženja.
- Sljedeći korak koji može zatvoriti preostalu tehničku neizvjesnost jest nadzirana, staging-only provjera na stvarnoj Windows sesiji; do tada promjena nije spremna za usvajanje.

**Status ciklusa 7:** aktualni CI na točnom PR #35 head-u neovisno je potvrđen uspješnim. Lokalna kompatibilnost i sigurno runtime ponašanje ostaju NEPROVJERENI. Stabilni operativni baseline i desetominutna aktivacija ostaju netaknuti.
