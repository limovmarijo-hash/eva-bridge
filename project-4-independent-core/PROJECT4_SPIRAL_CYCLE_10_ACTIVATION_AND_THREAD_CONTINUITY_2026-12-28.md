# Projekt 4 — Spiralni sustav napretka Eve
## Ciklus 10: potvrda aktivacije i razdvajanje uspješnog slanja od kontinuiteta razgovora

Datum: 2026-12-28 (Europe/Zagreb)
Kontrolna grana: `checkpoint/project4-spiral-cycle-10-2026-12-28`
PR #35: Draft, otvoren i nespojen
PR #35 head provjeren: `1c1bafa3065d2827d5411f87eb734bff3cfb6808`

## 1. Zaštićena polazna točka

- Poznati dobar baseline slanja poruke ostaje nepromijenjen.
- Desetominutni raspored, njegova skripta, stabilni Bridge/Consumer, lokalne baze, Ollama i postojeća konfiguracija nisu mijenjani.
- Nije pokrenut staging installer, lokalni restart, test tipkovnice ni promjena rasporeda.
- PR #34/#35 ostaju Draft; ovaj zapis nije odobrenje za instalaciju ili spajanje.

## 2. Najnoviji neovisni CI dokaz za PR #35

GitHub Actions run: `52226078244`
Točan head: `1c1bafa3065d2827d5411f87eb734bff3cfb6808`
Rezultat: **SUCCESS**, svih 6/6 poslova.

- PowerShell sintaksa: PowerShell 7 i Windows PowerShell 5.1 — PASS.
- Python unit-test poslovi: 3.10, 3.11, 3.12, 3.13 i 3.14 — PASS.
- CLI sintaksa u Python poslovima — PASS.

Ovo je CI dokaz za navedeni commit; ne dokazuje stvarno Windows UI Automation ponašanje na korisnikovu računalu.

## 3. Neovisno potvrđen Bridge rezultat

Task ID: `2e39b8288b9b4408a1af6b45bd0d8193`
Rezultat iz privatnog repozitorija `eva-local-bridge`, grana `results-v2`:
- status: `success`;
- dovršeno: `2026-12-28T05:15:42.056469Z`;
- akcija: `open_new_chatgpt_window_and_send`;
- 859 tekstualnih jedinica poslano;
- Enter poslan nakon teksta;
- composer fokusiran;
- host: `chatgpt.com`;
- prethodni prozor pronađen i zatvoren;
- `window_cleanup_success=true`;
- bez prijavljene cleanup pogreške.

Request i result imaju isti task ID. To potvrđuje uspjeh točno tog desktop zadatka.

## 4. Važan nalaz: isti razgovor nije potvrđen

Read-only pregled requesta i izvornog koda pokazao je:
- request izričito poziva `open_new_chatgpt_window_and_send`;
- `_open_new_chatgpt_window()` pokreće Chrome s `--new-window https://chatgpt.com/`;
- rezultat bilježi samo host `chatgpt.com`, ne puni URL, conversation/thread ID ni dokaz da je otvoren postojeći razgovor.

Stoga je tvrdnja ograničena: potvrđeno je otvaranje novog ChatGPT prozora i slanje poruke, ali **nije potvrđeno ponovno otvaranje istog razgovora/thread-a**. To ostaje otvoren projektni zahtjev. Ne smije se prikazati kao riješen samo zato što je Enter i slanje uspjelo.

Ovaj nalaz nije razlog za izmjenu stabilne desetominutne aktivacije. Nije izvršena nikakva promjena u launcheru, rasporedu ili lokalnoj konfiguraciji.

## 5. Spiralna odluka

**Sačuvati:** poznati dobar mehanizam slanja i čišćenja prozora, postojeći raspored i zadnji potvrđeni runtime rezultat.

**Ne raditi:** ne instalirati PR #35; ne mijenjati stabilnu aktivaciju; ne slati dodatni testni prompt; ne zatvarati ili preusmjeravati prozore; ne zaključivati da je kontinuitet thread-a riješen.

**Sljedeći najmanje rizičan korak:** zasebno istražiti, samo čitanjem i bez izvršavanja desktop akcija, postoji li siguran način identificiranja i ponovnog ciljanja postojećeg conversation URL-a/thread-a. Svaki budući prototip mora ostati izoliran od stabilne aktivacije i imati vlastite testove identiteta razgovora, foreground prozora i neponavljanja slanja.

## 6. Status

- Točan PR #35 CI head: **PASS**.
- Pojedinačni Bridge activation task: **SUCCESS**.
- Lokalna instalacija PR #35: **NIJE IZVRŠENA**.
- Windows UIA kompatibilnost nove omnibox provjere: **NEPROVJERENA**.
- Isti razgovor/thread ponovno ciljan: **NIJE POTVRĐENO**.
- Stabilna desetominutna aktivacija: **NETAKNUTA**.

**Zaključak ciklusa 10:** potvrđen je novi pojedinačni uspješan activation receipt i aktualni CI. Istodobno je očuvana važna razlika između slanja poruke i stvarnog kontinuiteta razgovora. Nema izmjene produkcijskog koda ni lokalnog runtimea.
