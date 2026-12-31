# Projekt 4 — Spiralni sustav napretka Eve, ciklus 37

Datum: 2026-12-28 (Europe/Zagreb)  
Radna grana: `research/project4-thread-continuation-consumer-audit-2026-12-28`  
Polazna grana: `research/project4-thread-state-cli-consumption-2026-12-28`  
Polazni commit: `893ebce302a6381a77e532ffe42585badf8f3e70`  
Opseg: read-only integracijski audit thread-state producer → receipt → CLI → sljedeća aktivacija. Bez lokalne instalacije i bez promjene stabilne desetominutne aktivacije.

## 1. Zaštićena polazna točka

Neovisno su dohvaćeni PR #89 i #90, njihovi točni head commitovi, patch-evi i GitHub Actions runovi.

- PR #89, head `41eb09f592c68b09d65ad708bc9abaae0a9c58ad`, run `52337073596`: SUCCESS; Windows output-path guard, Python 3.11–3.13 i LibreOffice acceptance poslovi prošli.
- PR #90, head `893ebce302a6381a77e532ffe42585badf8f3e70`, run `52337373715`: SUCCESS; Python 3.10–3.14 i Windows PowerShell provjere prošle.
- Oba PR-a ostaju Draft i nespojena.
- Ovaj audit ne mijenja `main`, stabilni Bridge, Task Scheduler, postojeću desetominutnu aktivaciju, Chrome prozore, lokalne baze ni Ollama.
- Nije izvršena lokalna Lenovo aktivacija niti UI Automation.

## 2. Lanac koji je sada dokazan pregledom koda

1. `Start-Eva-HandoffActivation.ps1` otvara novi Chrome prozor naredbom `--new-window https://chatgpt.com/`.
2. Nakon koreliranog odgovora, PowerShell provjerava identitet pripadajućeg Chrome HWND/PID-a i UIA omnibox. Čita thread ID prije i nakon ponovnog čitanja odgovora; odbija envelope ako se ID promijeni.
3. Response envelope nosi `thread_id`, `correlation_id`, `submitted_at`, `captured_at` i tekst odgovora.
4. `gpt_activation_consumer.py` provjerava correlation ID, oblik thread ID-a i tekst; računa SHA-256 i objavljuje receipt sa statusom `response_received`.
5. PR #90 popravlja CLI ugovor: selektor prima samo `event_id` i `response_text`, dok puni receipt ostaje odvojen za provjeru podrijetla. Nakon uspješne potrošnje odgovora CLI poziva `persist_confirmed_thread_identity`, koja ponovno učitava i uspoređuje točno odabrane receipt datoteke prije spremanja i arhiviranja.
6. Lokalno spremište čuva potvrđeni thread ID i provenance metapodatke, bez teksta odgovora i aktivnog URL-a.

## 3. Preostala integracijska praznina

Iako je potvrđeni thread ID sada moguće spremiti, pregledani consumer ga ne učitava pri sljedećoj aktivaciji:

- `ActivationConsumer.process_one()` svaki novi handoff i dalje poziva `Start-Eva-HandoffActivation.ps1`.
- Taj PowerShell launcher izričito otvara `--new-window` na početnoj ChatGPT stranici.
- `build_activation_prompt()` ne učitava `project4-thread-identity.json` i ne dodaje `expected_thread_id`.
- U pregledanom `gpt_activation_consumer.py` nema poziva Bridge akcije `continue_existing_chatgpt_thread_and_send`.
- Bridge capability za nastavak postojećeg razgovora postoji zasebno i zahtijeva neovisno predan `expected_thread_id`, ali samo postojanje te akcije ne povezuje je s ovim consumerom.

Zaključak: PR #90 popravlja pouzdanu potrošnju potvrđenih odgovora i trajno spremanje identiteta. **Ne dokazuje niti implementira da sljedeća aktivacija nastavlja isti razgovor.** Trenutačni consumer i dalje otvara novi prozor/razgovor.

## 4. Zašto se ne radi automatsko prebacivanje

Nije sigurno samo zamijeniti launcher ili proslijediti ID bez testiranja. Potrebno je odvojeno dokazati:
- čitanje spremljenog stanja i odbijanje missing/stale/invalid state;
- neovisnost očekivanog ID-a od aktivnog omnibox URL-a;
- da Bridge task producer stvarno šalje isti spremljeni ID kao `expected_thread_id`;
- da se provjera aktivnog Chrome HWND/PID/URL-a ponavlja prije slanja;
- da ne postoji fallback na novi prozor kada se thread ne može potvrditi;
- da neuspjeh ostavlja handoff/receipt netaknutim i ne arhivira nepotrošeni odgovor;
- da postojeća stabilna desetominutna aktivacija ostaje potpuno nepromijenjena dok staging dokaz ne bude dovršen.

## 5. Sljedeći najmanje rizičan korak

Na zasebnoj staging grani definirati adapter koji čita `project4-thread-identity.json` i priprema Bridge continuation task s neovisnim `expected_thread_id`. Prvo dodati unit/integration testove nad lažnim Bridge dispatcherom i fake state storeom; ne pozivati stvarni desktop Bridge i ne mijenjati stabilni aktivator. Testirati missing/stale state, promijenjen receipt, pogrešan aktivni URL, promjenu HWND/PID i zabranu slanja/fallbacka.

Tek nakon prolaska tih testova razmotriti odvojeni, nadzirani Lenovo staging test. Ne instalirati sada.

## 6. Dokazni status

| Tvrdnja | Status |
|---|---|
| Thread ID se očitava iz UIA omniboxa nakon potvrđenog odgovora | Potvrđeno statičkim pregledom PowerShella |
| Thread ID se veže uz correlation ID u response envelopeu | Potvrđeno statičkim pregledom |
| Consumer izdaje receipt s thread ID-em i SHA-256 | Potvrđeno statičkim pregledom |
| CLI sprema samo točno potrošene potvrđene receipt-e | Kod + CI PASS na PR #90 headu |
| Sljedeći consumer ciklus učitava spremljeni ID | Nije implementirano u pregledanom consumeru |
| Sljedeća aktivacija koristi Bridge continuation umjesto novog prozora | Nije implementirano u pregledanom consumeru |
| Isti razgovor potvrđen na Lenovo/Chrome UIA | Nije provjereno |
| Stabilna desetominutna aktivacija promijenjena | Nije; ostala netaknuta |

**Zaključak ciklusa 37:** zatvoren je audit porijekla thread ID-a i njegove pohrane. Preostala prepreka je nizvodna integracija spremljenog ID-a u sljedeći handoff. Ne ponavljati već prolazne testove receipt-a i path guardova; sljedeći razvojni ciklus usmjeriti samo na adapter/dispatcher i njegove negativne testove.
