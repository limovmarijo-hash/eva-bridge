# Projekt 4 — Spiralni sustav napretka Eve, ciklus 46

Datum: 2026-12-28 (Europe/Zagreb)
Polazna točka: ciklus 45 / PR #107, head `6e200ec7a9bb8c4de8d2c9913e97a76d69037dac`
Radna grana: `research/project4-json-integer-limit-parity-cycle46-2026-12-28`

## 1. Nalaz

Neovisni pregled nakon ciklusa 45 pronašao je još jednu razliku između JSON dekodera. Na Python runtimeovima s ograničenjem broja znamenki za pretvorbu cijelih brojeva, `json.loads` može baciti `ValueError` za predug cijeli broj. Lokalni Bridge tu iznimku pretvara u kontrolirani `BridgeError`, dok staging relay nije obuhvaćao `ValueError` i mogao je propustiti sirovu iznimku iz protokolskog sloja.

## 2. Izolirana korekcija

- Staging relay sada hvata `ValueError` zajedno s ostalim očekivanim pogreškama dekodiranja i vraća standardizirani `RelayProtocolError`.
- Dodan je test parnosti za ekstremno dug cijeli broj.
- Test se prilagođava runtimeu: provjerava odbijanje kada je ograničenje znamenki aktivno, a prihvaćanje na runtimeu bez takvog ograničenja.
- Nisu mijenjani task schema, operacijski allowlist, queue logika, lokalni Bridge parser ni aktivacijski runtime.

## 3. Granice

- Samo staging relay, regresijski test i dokumentacija ciklusa.
- PR je naslagan na PR #107, ne na `main`.
- Bez ActivationConsumer integracije, lokalne instalacije, promjene stabilne desetominutne aktivacije, Task Schedulera, Chrome/UIA, lokalnih baza ili modela.
- Bez tajni, plaćenih servisa ili financijskih aktivnosti.

## 4. Verifikacijski gate

Potrebno je potvrditi test na točnom završnom headu kroz Python 3.10–3.14 i Windows CI. Do tada je nalaz i korekcija predložena, ali ne i proglašena uspješnom.

## 5. Sljedeći korak

Nakon CI provjere, nastaviti auditirati protokolske granice samo ako postoji konkretan nepokriven slučaj. Ne povezivati staging relay s ActivationConsumerom bez zasebnog dokaznog ciklusa.
