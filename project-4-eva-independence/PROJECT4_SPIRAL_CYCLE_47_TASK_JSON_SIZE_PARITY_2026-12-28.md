# Projekt 4 — Spiralni sustav napretka Eve, ciklus 47

Datum: 2026-12-28 (Europe/Zagreb)
Polazna točka: ciklus 46 / PR #108, head `ecab2852674c8edb4bdaa4ed5b89daa7e0ea203d`
Radna grana: `research/project4-task-json-size-parity-cycle47-2026-12-28`

## 1. Neovisni nalaz

Ciklus 46 zatvorio je razliku u obradi `ValueError` pri dekodiranju ekstremno dugih cijelih brojeva. Daljnji pregled otkrio je još jednu razliku: lokalni Bridge ograničava ulazni task dokument na 3.000.000 UTF-8 bajtova u `validate_task`, dok je staging relay pri čitanju postojećih i pohranjenih taskova pozivao JSON dekoder bez istog ograničenja. Dokument s valjanim JSON objektom i dovoljno završnih razmaka mogao je zato proći relay dekodiranje iako bi ga Bridge odbio zbog veličine.

## 2. Izolirana korekcija

- Staging relay dekoder dobiva opcionalni `max_bytes` limit.
- Limit od 3.000.000 UTF-8 bajtova primjenjuje se na postojeće taskove, konkurentno zapisane taskove i pohranjene taskove.
- Rezultati nisu dobili novi limit jer Bridge nema odgovarajuće globalno ograničenje rezultata; ne uvodi se nedokazana pretpostavka o veličini rezultata.
- Neispravno UTF-8 kodiranje (surrogates u Python stringu) odbija se kontroliranom protokolskom pogreškom kada je limit aktivan.
- Dodan je regresijski test s valjanim task JSON-om koji prelazi 3 MB samo zbog završnih razmaka; Bridge i relay moraju ga oba odbiti.

## 3. Granice

- Samo staging relay, regresijski test i dokumentacija ciklusa.
- Naslagano na ciklus 46 / PR #108, ne na `main`.
- Bez ActivationConsumer integracije, lokalne instalacije, stabilne desetominutne aktivacije, Task Schedulera, Chrome/UIA, lokalnih baza ili modela.
- Bez tajni, plaćenih servisa ili financijskih aktivnosti.

## 4. Verifikacija

Kandidat se ne smatra potvrđenim dok Python 3.10–3.14 i Windows CI ne prođu na točnom završnom headu. Hosted CI neće se predstavljati kao dokaz lokalnog Bridge round-tripa ili stvarne ChatGPT aktivacije.

## 5. Sljedeći korak

Nakon CI provjere nastaviti spiralni audit samo ako se utvrdi konkretna nepokrivena razlika u granicama task/result protokola. Ne mijenjati stabilni runtime na temelju hosted CI-a.
