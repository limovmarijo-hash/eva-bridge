# Projekt 4 — Spiralni sustav napretka Eve, ciklus 49

Datum: 2026-12-28 (Europe/Zagreb)
Polazna točka: ciklus 48 / PR #110, head `846c8677ffa4e2e9d685baddeb6977a79af06854`
Radna grana: `research/project4-result-size-guard-cycle49-2026-12-28`

## 1. Neovisni nalaz

Neovisni pregled staging relay koda nakon ciklusa 48 potvrdio je da su taskovi iz `requests-v2` ograničeni na 3.000.000 UTF-8 bajtova na submit, create-race i status putanjama.

Pronađena je zasebna praznina: odgovor iz `results-v2` prolazio je kroz strogi JSON dekoder bez ograničenja veličine. To nije dokaz iskorištene ranjivosti, ali dopušta nepotrebno velik rezultat prije dekodiranja i ostavlja ulazno/izlaznu zaštitu nesimetričnom.

## 2. Izolirana korekcija

- Primijeniti postojeći limit od 3.000.000 UTF-8 bajtova i na pohranjeni rezultat prije JSON dekodiranja.
- Dodati regresijski test koji predaje valjan rezultat proširen preko limita i potvrđuje fail-closed odbijanje.
- Zadržati postojeći error code `invalid_result_json` i postojeću semantiku za valjane rezultate.
- Bez promjene task/result sheme, grana, Bridge runtimea ili ActivationConsumera.

## 3. Granice

- Samo staging relay, njegov test i ova evidencija.
- Naslagano na PR #110; nema promjena na `main`.
- Bez lokalne instalacije, stvarne aktivacije, Task Schedulera, Chrome/UIA, lokalnih baza ili modela.
- Bez tajni, plaćenih servisa ili financijskih aktivnosti.

## 4. Verifikacija

- Dodana je provjera prevelikog pohranjenog rezultata u `test_staging_bridge_task_relay.py`.
- CI se mora pokrenuti na točnom završnom headu ove grane prije nego što se rezultat proglasi potvrđenim.
- Hosted CI ne dokazuje lokalni Bridge round-trip ili stvarnu ChatGPT aktivaciju.

## 5. Sljedeći korak

Nakon CI provjere, nastaviti samo ako neovisni pregled pronađe novu konkretnu prazninu. Staging relay ostaje izoliran; ne integrirati ga u stabilni runtime na temelju hosted CI-a.
