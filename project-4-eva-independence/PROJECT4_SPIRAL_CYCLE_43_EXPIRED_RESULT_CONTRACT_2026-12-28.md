# Projekt 4 — Spiralni sustav napretka Eve, ciklus 43

Datum: 2026-12-28 (Europe/Zagreb)  
Polazna točka: ciklus 42 / PR #102, head `d980e3433ae6895da830cdf8f5bf470097ea2bbd`  
Radna grana: `research/project4-expired-error-result-contract-2026-12-28`

## 1. Neovisni nalaz

Usporedba staging relaya s lokalnim Bridge v2 validatorom otkrila je razliku u terminalnom ponašanju isteklog zadatka.

Bridge pri preuzimanju već isteklog zadatka odbija izvršavanje i objavljuje valjani terminalni rezultat:
- `status: error`
- `operation: rejected_or_failed`
- `error_code: task_expired`
- `completed_at` je nakon izvornog `expires_at`, jer je Bridge tek tada obradio zadatak.

Staging relay je prethodno odbijao svaki rezultat s `completed_at > expires_at` prije nego što je pregledao status i šifru pogreške. Time je stvarni Bridgeov terminalni ishod pogrešno prijavljivao kao neispravan rezultat, umjesto kao istek zadatka.

## 2. Izolirani popravak

- Uspješan rezultat i dalje mora imati `completed_at <= expires_at`.
- Samo Bridgeov terminalni error `task_expired` smije imati vrijeme završetka nakon isteka.
- Takav rezultat mapira se u javni relay status `expired`.
- Drugi zakašnjeli error rezultati i dalje se odbijaju.
- Vremena prije stvaranja zadatka i nerazumno buduća vremena i dalje se odbijaju.

## 3. Regresijski testovi

Dodana su dva testa:
- Bridgeov `task_expired` rezultat nakon isteka mora vratiti `expired`.
- Drugi error nakon isteka mora ostati odbijen s `result_timestamp_out_of_range`.

Postojeći test koji odbija zakašnjeli uspješan rezultat ostaje nepromijenjen.

## 4. Granice

- Samo staging relay i izolirani sintetički testovi.
- Nema ActivationConsumer integracije, stvarnog Git dispatcha, Lenovo instalacije, Chrome/UIA, Task Schedulera ni promjene stabilne desetominutne aktivacije.
- Nema izmjene `main`, stabilnih redova `requests` / `results`, SQLite ili Ollama.
- Nema tajni, plaćenih servisa ili financijskih aktivnosti.

## 5. Verifikacija

Puni Python 3.10–3.14 i Windows CI mora proći na točnom završnom headu. Hosted CI neće se predstavljati kao dokaz lokalnog Bridge round-tripa.
