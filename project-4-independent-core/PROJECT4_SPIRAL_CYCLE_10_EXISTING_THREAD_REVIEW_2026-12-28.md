# Projekt 4 — Spiralni sustav napretka Eve, ciklus 10

Datum: 2026-12-28 (Europe/Zagreb)  
Grana: `research/project4-existing-thread-reactivation-2026-12-28`  
PR: #41 — Draft, nije spojen  
Polazna kontrolna točka: `checkpoint/project4-new-chat-enter-success-2026-12-27-latest`

## 1. Neovisna provjera točnog koda i CI-ja

- Code/test head: `6866249314d3bef6b3c7c1794d9ed578413606c4`.
- GitHub Actions run: `52221172091`.
- Rezultat: 6/6 poslova SUCCESS — Python 3.10, 3.11, 3.12, 3.13, 3.14 i Windows PowerShell 5.1 sintaksa.
- Naknadni commit `4d71cf4a8d91db23d20fc0f4adc9a959ee11aa94` mijenja samo evidencijski dokument; ne mijenja izvršni kod ni testove.
- Staging installer pinovi provjereni su prema nepromjenjivom izvoru `409799c13acaaef374d75025b247cf59dfb39204`:
  - `eva_local_bridge.py`: `f4a1f71b421111b8c07f5bc41f01efbb71ad5a6c`;
  - `bridge_capabilities.py`: `7f974700f6bbaff7e7c1c3289af40ed6bc9638da`.
  Oba Git blob SHA-a odgovaraju pinovima u installeru.

## 2. Što je prototipom dokazano

Nova zasebna akcija `continue_existing_chatgpt_thread_and_send`:
- zahtijeva eksplicitni `expected_thread_id` valjanog formata;
- traži točno jedan Chrome UIA element `AutomationId=omnibox`;
- provjerava Chrome proces/klasu prozora, HTTPS i dopušteni ChatGPT host;
- prihvaća samo putanju `/c/<thread-id>` i uspoređuje ID s očekivanim;
- ponovno čita URL nakon fokusa composera i odbija slanje ako se ID promijenio;
- koristi samo već aktivni HWND i ne otvara novi prozor niti zatvara postojeći;
- zadržava postojeće akcije i njihov izlazni oblik nepromijenjenima.

Automatizirani testovi pokrivaju shemu, nevaljani/nepodudarni ID, odbijanje slanja kada se thread ne može potvrditi, nastavak na aktivnom HWND-u i odsutnost poziva za otvaranje/zatvaranje prozora.

## 3. Dva otvorena prihvatna blokatora

### A. Neovisni izvor očekivanog ID-a još nije dokazan
U pregledanim izmjenama Bridge akcija prima `expected_thread_id` kao polje zadatka. Nije dokazana implementacija koja taj ID čita iz neovisnog, unaprijed spremljenog lokalnog izvora i sigurno ga dodaje zadatku. Samo čitanje ID-a iz aktivnog omniboxa ne bi bilo neovisna potvrda.

Prije instalacije treba:
1. odrediti zaseban lokalni konfiguracijski/state izvor za očekivani ID;
2. ograničiti pristup i validirati format/porijeklo;
3. osigurati da task producer čita ID iz tog izvora, a ne iz istog aktivnog URL-a;
4. dodati testove za nedostajući, nevaljani i zastarjeli ID te potvrditi da se ništa ne šalje.

### B. Stvarni Windows/Chrome UIA nije provjeren
CI ne dokazuje da trenutačna Lenovo verzija Chromea izlaže jedinstveni `omnibox` s dostupnim `ValuePattern` URL-om. Nije provedena lokalna staging instalacija ni nadzirani test postojećeg razgovora. Prototip ostaje neinstaliran.

## 4. Dodatna sigurnosna napomena o staging installeru

Pregledani staging installer u konfiguraciji postavlja `auto_approve_powershell = $true`. Repo povijest bilježi da je ova mogućnost izričito zatražena za izolirani staging Bridge (PR #22). Pripadajuća funkcija izvršava PowerShell kao trenutačni korisnik, bez povišenih ovlasti; to nije sandbox i skripta može djelovati nad korisnički dostupnim datotekama i mrežom.

Ovo je postojeće, zasebno odobrenje ograničeno na izolirani staging, a ne novo odobrenje za stabilni Bridge. Ne mijenjati ni proširivati njegov opseg u ovom ciklusu. Ova postavka nije potrebna za dokazivanje samog thread-ID selektora; ne pokretati installer samo radi ovog testa. Stabilni Bridge i postojeći raspored ostaju netaknuti.

## 5. Operativna odluka

- PR #41 ostaje Draft i nespojen.
- Nema instalacije na Lenovo računalo.
- Nema promjena u `main`, stabilnom Bridgeu, desetominutnoj aktivaciji, Windows Task Scheduleru, lokalnim bazama, Ollama modelima ili Chrome prozorima.
- Postojeći potvrđeni postupak `open_new_chatgpt_window_and_send` ostaje zaštićena operativna kontrolna točka; ne zamjenjuje ga ovaj prototip.
- Nije dokazano da je aktivna desetominutna procedura nastavila isti razgovor; ona potvrđuje slanje u novom prozoru.

**Zaključak ciklusa 10:** prototip i CI su provjereni na točnom code/test headu, a staging pinovi odgovaraju izvorima. Sljedeći korak nije instalacija: prvo treba dovršiti neovisno lokalno spremanje/čitanje `expected_thread_id`, a zatim nadzirano potvrditi stvarni Chrome UIA na staging kopiji. Stabilni sustav ostaje nepromijenjen.
