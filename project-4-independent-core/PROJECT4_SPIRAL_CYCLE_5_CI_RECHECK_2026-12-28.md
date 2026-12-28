# Projekt 4 — Spiralni sustav napretka Eve
## Ciklus 5: završna CI provjera ciklusa 4

Datum: 2026-12-28 (Europe/Zagreb)
Radna grana: `research/project4-window-cleanup-url-guard-2026-12-28`
Povezani nacrt: PR #35, naslonjen na PR #34.

## 1. Polazna kontrolna točka
- Poznati dobar behavioral checkpoint za otvaranje, unos i slanje ostaje `bc7a9a0c5ef2dae058e377ca76f4a78a039a2d1c`.
- Zasebni checkpoint za uspješno slanje i cleanup ostaje `5ce95af39a097036c6c6e4aee155e6649125096`.
- Desetominutna aktivacija i njezina konfiguracija nisu predmet ovog ciklusa i ne smiju se mijenjati.
- Nema lokalnog pristupa ovoj sesiji za izvršavanje EVA Local Bridgea ili Windows UI Automation.

## 2. Završna provjera nakon ciklusa 4
Najnoviji head prije ove bilješke:
- Commit: `6e6b475bb7c8ee32350fe9e33cc198a6195ca675`.
- GitHub Actions run: `52204311984`.
- Rezultat: SUCCESS.
- Python matrica: 3.10, 3.11, 3.12, 3.13 i 3.14 — svi poslovi prošli.
- PowerShell sintaksa: PowerShell 7 i Windows PowerShell 5.1 — oba koraka prošla.
- Provjere unit testova i CLI sintakse završile su uspješno u svim odgovarajućim poslovima.

Prethodni neuspjeli CI pokušaji ostaju dio povijesti i nisu preimenovani niti prikazani kao uspješni. Završni uspjeh odnosi se samo na točno navedeni head i automatizirano okruženje.

## 3. Statički pregled promjene
- Završna provjera prije WM_CLOSE traži isključivo Chrome UI Automation kontrolu s AutomationId `omnibox`.
- Zahtijeva točno jednu kontrolu, očekivani Chrome PID i ControlType Edit.
- URL se čita iz ValuePattern-a; dopušten je samo HTTPS host `chatgpt.com` ili `chat.openai.com`.
- Nedostupna, dvosmislena ili nevaljana vrijednost zaustavlja cleanup prije WM_CLOSE.
- Nakon UIA provjere ponovno se provjeravaju HWND-ovi i foreground stanje.
- Staging installeri pinani su na izvorni commit `93eca6689638deca99a5cec752e5a5bc9904a88d` i odgovarajuće blob SHA vrijednosti.
- Neuspjeh cleanup-a ne smije ponavljati već uspješno poslanu poruku.

## 4. Što CI ne dokazuje
Uspješan CI ne dokazuje da stvarni Chrome na Lenovo računalu izlaže adresnu traku s očekivanim AutomationId-om, niti da ValuePattern vraća URL aktivne kartice. Nije izvršena lokalna instalacija, lokalni Bridge test ni ponašajni UI test.

## 5. Odluka i sljedeći korak
- PR #34 i PR #35 ostaju Draft i nespojeni.
- Ne pokretati instalacijske skripte iz ovog ciklusa.
- Ne mijenjati main, poznati dobar checkpoint, stabilni Bridge, Consumer, Windows rasporede, desetominutnu aktivaciju, baze, modele ili Chrome prozore.
- Sljedeći tehnički gate je nadzirani staging test na stvarnoj Windows sesiji: potvrditi omnibox AutomationId i ValuePattern; testirati ChatGPT URL, ne-ChatGPT URL, nedostupnu/višestruku kontrolu; dokazati da cleanup ne ponavlja slanje i da novi prozor ostaje foreground.

**Status ciklusa 5:** ciklus 4 ima završni CI SUCCESS na zadnjem commitu. Lokalna kompatibilnost i sigurno runtime ponašanje ostaju NEPROVJERENI; poznati dobar baseline ostaje jedini odobreni postupak.