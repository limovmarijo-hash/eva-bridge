# Projekt 4 — Spiralni sustav napretka Eve, ciklus 14
## Audit integracije identiteta razgovora i GPT response receipt-a

Datum: 2026-12-28 (Europe/Zagreb)  
Grana: `research/project4-thread-state-integration-audit-2026-12-28`  
Polazna točka: PR #48 head `6441d506012fe3e140d072ba90b2530f430ac4bd`  
Opseg: samo dokumentacijski, read-only pregled izoliranih razvojnih grana. Bez izmjene izvršnog koda.

## 1. Zaštićena polazna točka

- `main` ostaje nepromijenjen.
- Stabilna desetominutna aktivacija, Task Scheduler, Bridge, Consumer, Chrome, SQLite i Ollama nisu mijenjani.
- Nije pokrenut staging installer ni desktop/UI Automation akcija.
- PR #41, #46 i #48 ostaju zasebni Draft PR-ovi; ovaj audit nije odobrenje za instalaciju ili spajanje.

## 2. Pregledani izvori

- PR #41, grana `research/project4-existing-thread-reactivation-2026-12-28`, head `cf5cb19aa6382d0dd8b214599046ee38aeff6237`.
- PR #46, grana `research/project4-thread-state-store-2026-12-28`, head `36745ab1b9296b0b836c676f08d7d20b8d4258b3`.
- PR #48, grana `research/project4-thread-state-parent-path-guard-2026-12-28`, head `6441d506012fe3e140d072ba90b2530f430ac4bd`.

## 3. Potvrđeni integracijski jaz

Read-only pregled PR #41 pokazuje da akcija `continue_existing_chatgpt_thread_and_send` zahtijeva `expected_thread_id` kao parametar zadatka. Provjerava foreground Chrome prozor, jedinstveni UIA omnibox, HTTPS ChatGPT URL, rutu `/c/<thread-id>` i podudaranje s očekivanim ID-em. Nakon fokusa ponovno provjerava URL. To je fail-closed provjera, ali očekivani ID mora doći izvan trenutačnog URL-a.

Pregled PR #46/#48 pokazuje da `thread_identity_state.py` može pohraniti potvrđeni thread ID samo uz receipt koji uključuje:
- `status=response_received`;
- `thread_id`;
- event ID i correlation UUID;
- UTC vrijeme primitka;
- tekst odgovora i podudarni SHA-256.

Istodobno, GPT response receipt koji trenutačno uvozi `eva_local_bridge.py` ima strogo definirana polja `schema_version`, `event_id`, `correlation_id`, `status`, `recorded_at`, `response_received_at`, `response_sha256` i `response_text`. **Ne sadrži `thread_id`.**

U pregledanim datotekama PR-a #41 nije pronađena integracija koja učitava `expected_thread_id` iz `thread_identity_state.py`, niti adapter koji sigurno veže Bridge/UIA potvrdu identiteta razgovora uz GPT response receipt. Stoga se PR #41 i PR #46/#48 trenutačno ne mogu smatrati jednim dovršenim end-to-end tokom.

## 4. Sigurnosno značenje

- Ne smije se popuniti nedostajući `thread_id` nagađanjem ili jednostavnim kopiranjem trenutačnog URL-a u receipt koji bi zatim sam sebe proglasio pouzdanim.
- Response receipt bez neovisno utvrđenog identiteta razgovora nije dovoljan za trajnu potvrdu thread identiteta.
- UIA očitanje URL-a može biti dokaz opažanja, ali ne smije samo po sebi postati neovisni izvor očekivanog ID-a.
- Receipt issuer authentication ostaje zasebno otvoreno pitanje; SHA-256 dokazuje integritet sadržaja u odnosu na hash, ne identitet izdavatelja.
- CI potvrđuje sintaksu i testove na runnerima, ne stvarni UIA izvor na Lenovo računalu.

## 5. Sljedeći najmanje rizičan korak

Prije bilo kakve implementacije izraditi izolirani ugovorni dizajn za trodijelno povezivanje:
1. prethodno potvrđeni thread ID iz lokalnog, privatnog i kontroliranog stanja;
2. Bridge/UIA opažanje istog foreground razgovora, vezano uz activation event i correlation ID;
3. GPT response receipt istog eventa, uz provjeru podrijetla i integriteta.

Tek nakon što se definira tko izdaje svaki dokaz, kako se veže uz isti događaj i kako se sprečava replay ili zamjena razgovora, smije se razmotriti izolirani adapter i njegovi testovi. Lokalna provjera stvarnog UIA tree-a i Windows ACL/junction ponašanja ostaje zaseban staging prihvatni test.

## 6. Status ciklusa 14

- Integracijski jaz između PR #41 i PR #46/#48: **POTVRĐEN READ-ONLY PREGLEDOM**.
- Nedostatak `thread_id` u postojećem GPT response receipt-u: **POTVRĐEN**.
- End-to-end kontinuitet istog razgovora: **NIJE DOKAZAN**.
- Receipt issuer authentication: **NERIJEŠENO**.
- Lokalna Lenovo UIA provjera: **NIJE IZVRŠENA**.
- Stabilna desetominutna aktivacija: **NETAKNUTA**.
- Izvršni kod: **NIJE MIJENJAN**.

Zaključak: ciklus 14 ne dodaje novu funkcionalnost na temelju pretpostavki. Precizno određuje nedostajuću vezu između već razvijenih komponenti i sprječava da se tri zasebna CI-uspješna dijela pogrešno predstave kao potvrđen kontinuitet razgovora.
