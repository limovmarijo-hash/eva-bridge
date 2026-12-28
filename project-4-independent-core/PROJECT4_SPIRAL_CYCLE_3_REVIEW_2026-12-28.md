# Projekt 4 — Spiralni sustav napretka Eve
## Ciklus 3: sigurnosna revizija zatvaranja starog ChatGPT prozora

Datum: 2026-12-28 (Europe/Zagreb)
Radna grana: `research/project4-window-cleanup-url-guard-2026-12-28`
Povezani nacrti: PR #34 i PR #35
Status: revizija i dokumentacija; nema lokalne instalacije ni promjene stabilne automatizacije.

## 1. Polazna kontrolna točka — što se čuva

- Poznati dobar behavioral checkpoint za novo otvaranje, unos i slanje poruke ostaje `bc7a9a0c5ef2dae058e377ca76f4a78a039a2d1c`.
- Checkpoint za uspješno slanje i cleanup ostaje `5ce95af39a097036c66c6e4aee155e6649125096`.
- Desetominutna aktivacija ima zabilježen niz uspješnih Bridge ciklusa; to nije jamstvo buduće neprekidne dostupnosti, ali jest postojeći dokaz koji ne treba ponovno testirati bez razloga.
- Desetominutni raspored, njegova skripta i stabilna konfiguracija nisu mijenjani.
- `main`, lokalni Bridge, Consumer, Chrome prozori, lokalne baze i Ollama modeli nisu mijenjani.

## 2. Potvrđena sigurnosna razlika u PR #35

PR #35 dodaje ponovno čitanje URL-a starog prozora prije `WM_CLOSE`. GitHub Actions run `52187834831` završio je uspješno: Python 3.10–3.14, 214 testova po matrici, `py_compile`, PowerShell 7 i Windows PowerShell 5.1.

To potvrđuje automatizirane regresijske provjere, ali ne dokazuje stvarno ponašanje UI Automation u prijavljenoj Windows sesiji.

### Dodatna revizija

U kodu PR #35 završna provjera prolazi kroz sve potomke UIA stabla starog Chrome HWND-a i prikuplja svaki ValuePattern sadržaj koji izgleda kao HTTP(S) URL. Ne ograničava se dokazivo na aktivni Chrome omnibox/address-bar kontrolni element.

Zato uvjet "točno jedan jedinstven URL" sam po sebi još ne dokazuje da je to URL aktivne kartice. Potrebno je ciljano identificirati kontrolu adresne trake i pročitati njezinu trenutačnu vrijednost. Ambigvitet, nedostupna kontrola ili nesklad moraju značiti preskakanje zatvaranja.

Ova je primjedba zabilježena na PR #35 komentarom `8133458423`.

## 3. Obvezni sljedeći testovi

Prije bilo kakve lokalne instalacije ili usvajanja:

1. Aktivna kartica prikazuje ChatGPT, a provjerena je upravo aktivna adresna traka.
2. Aktivna kartica prikazuje drugu domenu, iako neki drugi potomak UIA stabla sadrži ChatGPT URL — zatvaranje mora biti odbijeno.
3. Postoji više URL-vrijednosti — zatvaranje mora biti odbijeno.
4. Adresna traka ili njezin ValuePattern nisu dostupni — zatvaranje mora biti odbijeno.
5. U svim slučajevima preskakanja cleanup-a već uspješno poslana poruka ostaje uspješna i ne ponavlja se.
6. Novi ChatGPT prozor ostaje foreground.

Testovi koji samo traže tekst u PowerShell skripti nisu zamjena za ove provjere ponašanja.

## 4. Legacy raspored — otvoreno odstupanje

Read-only nalaz iz ciklusa 2 potvrdio je da je stari dvosatni Windows zadatak izričito `Enabled = true`, s ponavljanjem `PT2H` i akcijom koja pokreće postojeći `EVA-Main.ps1`.

To je u sukobu s ranije zabilježenom namjerom da taj zadatak bude neaktivan. Ipak, važeće pravilo očuvanja je da ga se ne mijenja, ne pokreće i ne briše. Ovaj ciklus ga nije dirao. Ne smije se tvrditi da je neaktivan dok novo read-only očitanje ne dokaže drukčije.

## 5. Ograničenja ovog ciklusa

- U ovoj sesiji dostupan je GitHub radni tok, ali nije dostupan alat za izravno izvršavanje lokalnog EVA Bridgea ili Windows UI Automation.
- Nije pokrenut lokalni test, instalacijski skript, Bridge, Consumer ni Chrome radnja.
- PR #34 i PR #35 ostaju Draft; nijedan nije spojen.
- Nema tvrdnje da je novi cleanup aktivan na Lenovo računalu.

## 6. Sljedeća spirala

Sljedeći korisni korak nije nova izmjena rasporeda ni još jedan test slanja. To je preciziranje UIA selektora za aktivni omnibox, dodavanje ponašajnih regresijskih testova za aktivni URL i višestruke URL-ove, zatim zasebna nadzirana lokalna staging provjera. Do tada ostaje poznati dobar baseline bez instalacije PR #34/#35.

**Status ciklusa 3:** sigurnosni nedostatak preciznije je izoliran i evidentiran; automatizirani CI je prošao, ali lokalni dokaz još nedostaje. Stabilna desetominutna aktivacija ostaje netaknuta.
