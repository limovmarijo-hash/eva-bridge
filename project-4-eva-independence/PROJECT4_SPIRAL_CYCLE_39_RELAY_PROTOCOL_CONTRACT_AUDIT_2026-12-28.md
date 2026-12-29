# Projekt 4 — Spiralni sustav napretka Eve, ciklus 39

Datum: 2026-12-28 (Europe/Zagreb)  
Polazna grana: `research/project4-thread-continuation-adapter-2026-12-28`  
Polazni commit: `96782330da8bd2e870deda24391b87958368f539`  
Radna grana: `research/project4-relay-contract-audit-2026-12-28`

## 1. Cilj ciklusa

Prije bilo kakvog spajanja adaptera iz ciklusa 38 s ActivationConsumerom, neovisno provjeriti stvarni ugovor Bridge v2 i razdvojiti dvije postojeće relay funkcije: GPT razvojne handoff potvrde i Bridge task zahtjeve/rezultate.

## 2. Dokazni nalazi

Pregledani su `BRIDGE_TASK_PROTOCOL.md`, `eva_local_bridge.py`, `bridge_capabilities.py`, `gpt_activation_consumer.py` i `thread_identity_state.py` na točnom headu ciklusa 38.

Potvrđeno:
- Bridge `validate_task` prihvaća schema_version 1 i 2; mutirajuće capability operacije zahtijevaju verziju 2.
- Stvarni desktop-action allowlist uključuje `continue_existing_chatgpt_thread_and_send` s točno tri polja: `action`, `text`, `expected_thread_id`. Starija protokolna dokumentacija taj oblik nije navodila.
- Bridge konfigurira `request_branch` i `result_branch` odvojeno; stabilni zadani nazivi su `requests` i `results`, a staging instalacija koristi `requests-v2` i `results-v2`.
- Bridge task zahtjev je `tasks/<task_id>.json` na request grani; rezultat je `results/<task_id>.json` na result grani.
- Uspješan rezultat koristi `status=success` i isto `task_id`; neuspjeh koristi `status=error`, `operation=rejected_or_failed` i `error_code`.
- ActivationConsumer čita razvojne handoff događaje i objavljuje GPT potvrde na svojoj konfiguriranoj result grani. Ne stvara Bridge taskove na request grani i ne čita Bridge task rezultate iz `results/`.

## 3. Promjena u ovom ciklusu

Ažurirana je samo `BRIDGE_TASK_PROTOCOL.md`:
- dodani su nedostajući desktop-action oblici, uključujući postojeći-thread nastavak;
- dokumentiran je stvarni uspješni i neuspješni result ugovor;
- izričito je razdvojena ActivationConsumer potvrda od Bridge task dispatch/result protokola;
- definirana je granica da budući writer/reader mora koristiti konfigurirane staging grane, a ne stabilne redove.

Novi blob: `c960a26f44d9627d34822c8dadd903ea65bb44cf`  
Commit: `88280ab4defb46efdebe6fa0c11d763001c7c0e7`

## 4. Granice i provjera

- Dokumentacijska promjena na izoliranoj grani, naslagana na Draft PR #93.
- Nema runtime koda, consumer wiring promjene, task dispatcha, Bridge poziva, Chrome/UIA akcije ni lokalne instalacije.
- Nisu mijenjani stabilna desetominutna aktivacija, Task Scheduler, SQLite, Ollama, lokalne konfiguracije ni relay repozitorij.
- Nema promjena na `main`, nema mergea.
- Nema plaćenih servisa, API-ja, tajni ni stvarnih financijskih transakcija.
- Provjera sadržaja nakon upisa potvrdila je prisutnost postojećeg-thread actiona, error result ugovora, razdvajanja consumer funkcije i staging-only granice. CI još nije pokrenut za ovaj commit u trenutku nastanka izvještaja.

## 5. Sljedeći sigurni korak

Izraditi zaseban staging-only Bridge relay writer/reader s injektiranim Git runnerom i testovima koji dokazuju: točno konfigurirane branch refove, atomarno/neizmjenjivo kreiranje taska, isti task ID u rezultatu, odbijanje konfliktnog duplikata, expiry/timeout, malformed ili error rezultat i jasnu razliku između `queued` i potvrđenog Bridge rezultata. Ne povezivati ga s ActivationConsumerom ili stabilnom desetominutnom aktivacijom dok ti testovi i neovisna provjera ne prođu.
