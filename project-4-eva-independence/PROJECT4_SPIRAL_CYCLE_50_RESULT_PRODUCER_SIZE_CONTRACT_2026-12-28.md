# Projekt 4 — Spiralni sustav napretka Eve, ciklus 50

Datum: 2026-12-28 (Europe/Zagreb)
Polazna točka: ciklus 49 / PR #112, head `4ed09ddba0e997efde1a0ca4f476a9b2072b913b`
Radna grana: `research/project4-result-producer-size-contract-cycle50-2026-12-28`

## 1. Neovisni nalaz

Ciklus 49 ograničio je dekodiranje pohranjenih rezultata u staging relayu na 3.000.000 UTF-8 bajtova. Pregled proizvođača rezultata otkrio je da stabilni Bridge `publish_result` nije imao odgovarajuću granicu. Stoga bi Bridge mogao objaviti uspješan rezultat koji staging relay zatim odbija kao `invalid_result_json`, ostavljajući task bez čitljivog terminalnog ishoda.

Ovo je kontraktna asimetrija između proizvođača i potrošača; nije dokaz da je došlo do takvog događaja u stvarnom radu.

## 2. Izolirana korekcija

- Definirati zajedničku granicu proizvedenog JSON rezultata od 3.000.000 UTF-8 bajtova u Bridge kodu.
- Prije pisanja i objave izračunati stvarnu UTF-8 veličinu serijaliziranog dokumenta.
- Ako je rezultat prevelik, umjesto nečitljivog uspješnog rezultata objaviti mali terminalni protokolni error: `status=error`, `operation=rejected_or_failed`, `error_code=result_too_large`.
- Dodati regresijski test s višebajtnim znakovima kako bi se dokazalo da se limit mjeri u UTF-8 bajtovima i da se objavljuje čitljiv terminalni rezultat.

## 3. Granice

- Promjena je samo u izoliranoj Draft grani naslaganoj na PR #112.
- Nema izmjena na `main`, nema mergea i nema instalacije u stabilni lokalni runtime.
- Nema promjena ActivationConsumera, desetominutne aktivacije, Task Schedulera, Chrome/UIA ili konfiguracije.
- Bez tajni, plaćenih servisa ili financijskih aktivnosti.

## 4. Verifikacija

- CI mora proći na točnom završnom headu ove grane.
- Test provjerava serijalizirani zapis nakon poziva `publish_result`, ne samo privatnu pomoćnu funkciju.
- Hosted CI ne dokazuje lokalni Bridge round-trip ni stvarnu ChatGPT aktivaciju.

## 5. Sljedeći korak

Neovisno pregledati producer/consumer ugovor i točan CI head. Zadržati promjenu kao Draft dok se ne potvrde CI i kompatibilnost protokola.
