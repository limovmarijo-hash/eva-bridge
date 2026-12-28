# Projekt 4 — Spiralni sustav napretka Eve, ciklus 38

Datum: 2026-12-28 (Europe/Zagreb)  
Polazna grana: `research/project4-thread-continuation-consumer-audit-2026-12-28`  
Polazni commit: `4afb8340cb65093cdff4e8d728733f3e91913e1c`  
Radna grana: `research/project4-thread-continuation-adapter-2026-12-28`

## 1. Cilj ciklusa

Nastaviti točno iz integracijske praznine utvrđene ciklusom 37: postoji provjerena pohrana identiteta razgovora i zasebna Bridge desktop akcija za nastavak postojećeg razgovora, ali consumer još ne povezuje te dvije mogućnosti.

## 2. Izolirana implementacija

Dodana je datoteka `thread_continuation_adapter.py` s dva uska ulaza:

- `build_continuation_parameters` učitava identitet isključivo preko postojećeg `load_confirmed_thread_state` i sastavlja točan skup parametara za `continue_existing_chatgpt_thread_and_send`.
- `dispatch_existing_thread_continuation` predaje samo operaciju `desktop_action` i te parametre injektiranom dispatcheru.

Očekivani thread ID ne prima se kao argument pozivatelja i ne izvodi se iz aktivnog prozora. Čita se iz postojećeg provenance-checked lokalnog stanja, koje već odbija nedostajuće, nevaljano, zastarjelo, preveliko ili preusmjereno stanje.

Tekst je ograničen na 1.000 znakova, u skladu s postojećim Bridge desktop-action ugovorom.

## 3. Negativni testovi

Dodano je sedam testova:
- točni parametri i neovisno podrijetlo thread ID-a;
- dispatch samo postojeće-thread akcije;
- nedostajuće stanje — nema dispatcha;
- zastarjelo stanje — nema dispatcha;
- nevaljana shema — nema dispatcha;
- nevaljan tekst — nema čitanja/dispatcha;
- pogreška dispatchera propagira se bez fallbacka na novi prozor.

Postojeći testovi u `test_bridge_capabilities.py` već pokrivaju provjeru stvarnog URL-a, nepodudarnog thread ID-a, foreground HWND-a i zabranu slanja kad provjera ne prođe.

## 4. Granice — što NIJE promijenjeno

- Adapter je staging seam; nije povezan sa `ActivationConsumer`.
- Nije dodan Git/relay task writer ni automatsko slanje Bridge zadatka.
- Nije pozvan stvarni desktop Bridge.
- Nije pokrenut Chrome/UI Automation.
- Nije mijenjan Task Scheduler, stabilna desetominutna aktivacija, instalacija, lokalna konfiguracija, SQLite ni Ollama.
- Nije mijenjan `main`; nema mergea.
- Nema plaćenih servisa, API-ja, pretplata ni stvarnih financijskih transakcija.

Namjerno je zadržana granica između pripreme sigurnog zahtjeva i stvarnog izvršenja. Uspjeh unit testa ne dokazuje da je Bridge task poslan ili da je poruka stvarno poslana u ChatGPT.

## 5. Prihvatni kriteriji za ovaj ciklus

1. Python testna matrica 3.10–3.14 prolazi na točnom head commitu.
2. Novi testovi potvrđuju da se dispatch ne događa za missing/stale/invalid state.
3. Nema fallbacka na `open_new_chatgpt_window_and_send`.
4. Postojeći testovi Bridge thread capability ostaju zeleni.
5. Staging adapter ostaje neinstaliran i neaktivan dok se zasebno ne dokaže relay task dispatch i nadzirani lokalni UI test.

## 6. Sljedeći korak

Nakon CI provjere, sljedeći ciklus treba istražiti najmanje rizičan način predaje Bridge v2 zadatka iz consumer okruženja na `requests-v2` i koreliranog čitanja rezultata iz `results-v2`, bez prebacivanja ili mijenjanja stabilnog `results` workflowa. Prije povezivanja consumer-a dodati testove za duplikate task ID-a, timeout, istek zadatka, neuspješan Bridge rezultat i idempotentno ponovno pokretanje.

**Status ciklusa 38 nakon CI:** adapter i testovi implementirani u izoliranoj grani; CI i stvarni lokalni dispatch još nisu potvrđeni.
