# Projekt 4 — Spiralni sustav napretka Eve, ciklus 11

Datum: 2026-12-28 (Europe/Zagreb)  
Grana: `research/project4-existing-thread-reactivation-2026-12-28`  
Opseg: read-only provjera izvora identiteta razgovora za prototip iz ciklusa 10.

## 1. Polazna kontrolna točka

Ciklus 10 dodao je izoliranu Bridge akciju `continue_existing_chatgpt_thread_and_send`. Ona fail-closed provjerava aktivni Chrome prozor, HTTPS ChatGPT host, točnu `/c/<thread-id>` putanju i podudaranje s `expected_thread_id`. CI je potvrđen na code/test headu `6866249314d3bef6b3c7c1794d9ed578413606c4` (run `52221172091`), a evidencijski commit `4d71cf4a8d91db23d20fc0f4adc9a959ee11aa94` ima dodatni uspješan CI run `52221244122`.

## 2. Nova provjera izvora podataka

Ponovno su dohvaćene i pregledane sljedeće datoteke s grane:

- `Start-Eva-HandoffActivation.ps1`, blob `10c5719b6bf7180c0970bec9bc3d51aec4470b39`;
- `project-4-eva-independence/development_handoff.py`, blob `0a10d6aa15f5deed68f7b9793165a18798db25a0`;
- `project-4-eva-independence/gpt_activation_consumer.py`, blob `3e491892686492b9451507411d43a0b145c6db97`;
- `project-4-eva-independence/bridge_capabilities.py`, blob `7f974700f6bbaff7e7c1c3289af40ed6bc9638da`.

Rezultati statičke provjere:

1. Bridge capability prima `expected_thread_id` kao obvezni parametar zadatka i provjerava njegov format.
2. Aktivni URL se neovisno čita iz Chrome UI Automation omniboxa, a ID se uspoređuje s predanim očekivanim ID-em.
3. `development_handoff.py` i `gpt_activation_consumer.py` u pregledanim verzijama ne sadrže `expected_thread_id` niti implementaciju njegova pribavljanja iz trajnog lokalnog izvora.
4. `Start-Eva-HandoffActivation.ps1` otvara novi ChatGPT prozor i potvrđuje odgovor, ali ne čita URL/thread ID iz omniboxa.
5. Postojeći `GPT-Handoff-OwnedWindow.json` zapis sadrži identitet prozora (handle, process ID, correlation ID i vrijeme), ali ne sadrži ID razgovora.

To potvrđuje da je provjera identiteta razgovora u samoj Bridge akciji implementirana, ali da lanac porijekla očekivanog ID-a još nije dovršen. Valjan format ID-a nije dokaz da je ID pribavljen iz neovisnog izvora.

## 3. Sigurnosna odluka

Ne mijenjati postojeći Bridge zadatak tako da sam nauči očekivani ID iz aktivnog omniboxa. To bi uklonilo neovisnost provjere.

Ne instalirati prototip niti mijenjati stabilnu desetominutnu aktivaciju, Windows Task Scheduler, stabilni Bridge, postojeće lokalne konfiguracije ili Chrome prozore.

## 4. Sljedeći konkretan korak

Na zasebnoj razvojnoj grani definirati i testirati mali lokalni zapis stanja razgovora:

- verzionirana shema i stroga validacija thread ID-a;
- ID se zapisuje samo nakon potvrđenog uspješnog odgovora u stvarnom razgovoru;
- ID se čita iz lokalnog stanja, nikad iz istog aktivnog URL-a koji se zatim provjerava;
- atomarno zapisivanje, ograničen pristup i odbijanje nedostajućeg, nevaljanog ili zastarjelog zapisa;
- testovi za neovisno porijeklo, promjenu razgovora i neuspješno/pending slanje.

Tek nakon dokazivanja tog lanca i zasebne nadzirane Lenovo UIA provjere može se razmatrati staging integracija.

## 5. Dokazni status

- CI koda ciklusa 10: potvrđen PASS na Python 3.10–3.14 i Windows PowerShell 5.1.
- Statička provjera navedenih četiriju datoteka: provedena.
- Neovisni lokalni izvor thread ID-a: nije pronađen u pregledanim datotekama.
- Stvarni Chrome UIA na Lenovo računalu: nije provjeren.
- Instalacija prototipa: nije izvršena.
- Stabilne funkcionalnosti: nisu mijenjane.

**Zaključak ciklusa 11:** sljedeća prepreka nije više selektor aktivnog razgovora, nego dokazano porijeklo očekivanog ID-a. Razvoj se nastavlja od te prepreke, bez ponavljanja testova selektora i bez diranja stabilnog sustava.
