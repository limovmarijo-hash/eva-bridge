# Projekt 4 — Spiralni sustav napretka Eve
## Ciklus 8: neovisna provjera aktualnog PR #35 head-a

Datum: 2026-12-28 (Europe/Zagreb)
PR: #35 — Draft, otvoren, nespojen
Radna grana: `research/project4-window-cleanup-url-guard-2026-12-28`
Provjereni head prije ove dokumentacijske bilješke: `605d058674b0a4a537a94627681e7cfdf7c8db7e`

## 1. Polazna kontrolna točka i zaštita
- Poznati dobar behavioral checkpoint za otvaranje, unos i slanje ostaje `bc7a9a0c5ef2dae058e377ca76f4a78a039a2d1c`.
- Checkpoint za uspješno slanje i cleanup ostaje `5ce95af39a097036c6c6e4aee155e6649125096`.
- Zaštićena desetominutna aktivacija, stabilni Bridge, Consumer, Windows rasporedi, lokalne baze, Ollama modeli, konfiguracija i postojeći Chrome prozori nisu mijenjani.
- Nije pokrenut staging installer niti je izvršena lokalna instalacija.

## 2. Najnoviji neovisni CI dokaz
GitHub Actions run: `52215173151`
Head SHA: `605d058674b0a4a537a94627681e7cfdf7c8db7e`
Rezultat: **SUCCESS**.

Uspješno završeni poslovi:
- Python unit-test matrica: 3.10, 3.11, 3.12, 3.13 i 3.14.
- PowerShell parsiranje: PowerShell 7 i Windows PowerShell 5.1.
- CLI sintaksa u svim Python poslovima.

Ovaj CI rezultat odnosi se na točno navedeni head i ne treba ga zamijeniti starijim uspješnim runovima.

## 3. Što je aktualni kod promijenio
- Završna provjera prije `WM_CLOSE` traži samo Chrome UI Automation kontrolu s `AutomationId=omnibox`.
- Zahtijeva točno jednu kontrolu, očekivani Chrome PID i `ControlType.Edit`.
- URL se čita iz `ValuePattern`; dopušteni su samo HTTPS hostovi `chatgpt.com` i `chat.openai.com`.
- Nedostupna, dvosmislena ili nevaljana vrijednost zaustavlja cleanup prije `WM_CLOSE`.
- Nakon UIA čitanja ponovno se provjeravaju oba HWND-a i foreground stanje.
- Neuspješan cleanup ne smije poništiti već uspješno poslanu poruku niti pokrenuti ponovljeno slanje.
- Oba staging installera imaju osvježene commit/blob pinove; njihova promjena ostaje samo u razvojnoj grani.

## 4. Granice dokaza
CI potvrđuje automatizirane testove i parsiranje PowerShell skripti. Ne potvrđuje:
- da Chrome na stvarnom Lenovo računalu izlaže adresnu traku s `AutomationId=omnibox`;
- da `ValuePattern` vraća trenutačni URL aktivne kartice;
- ponašanje stvarnog UIA stabla za ChatGPT, ne-ChatGPT, višestruke ili nedostupne kontrole;
- da su staging installeri lokalno kompatibilni.

Testovi u ovoj grani uključuju statičku provjeru sadržaja skripte i mockiranu propagaciju pogreške; to nije zamjena za ponašajni Windows UI Automation test.

## 5. Odluka i sljedeći gate
- PR #34 i PR #35 ostaju Draft i nespojeni.
- Ne mijenjati `main`, stabilni Bridge, Consumer, desetominutnu aktivaciju, Windows rasporede, lokalne baze, modele ili Chrome prozore.
- Ne pokretati instalacijske skripte iz ovog okruženja.
- Sljedeći tehnički gate ostaje nadzirani staging test na stvarnoj Windows sesiji, s provjerom stvarnog omnibox AutomationId/ValuePattern-a, fail-closed ponašanja, očuvanja foreground prozora i neponavljanja već poslane poruke.

**Status ciklusa 8:** najnoviji CI na točnom PR #35 head-u neovisno je potvrđen uspješnim. Lokalna kompatibilnost i sigurno runtime ponašanje ostaju **NEPROVJERENI**. Jedini odobreni operativni baseline ostaje poznati dobar postupak; stabilna desetominutna aktivacija ostaje netaknuta.
