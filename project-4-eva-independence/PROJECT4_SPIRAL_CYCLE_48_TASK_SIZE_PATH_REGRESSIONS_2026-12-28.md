# Projekt 4 — Spiralni sustav napretka Eve, ciklus 48

Datum: 2026-12-28 (Europe/Zagreb)
Polazna točka: ciklus 47 / PR #109, head `9c78b071e39a1f6a339fae41fb9e119e84721ecc`
Radna grana: `research/project4-task-size-path-regressions-cycle48-2026-12-28`

## 1. Neovisni nalaz

Pregled ciklusa 47 potvrdio je da je produkcijski staging relay pozvao novi limit od 3.000.000 UTF-8 bajtova na sva tri relevantna mjesta: postojeći task pri ponovljenoj predaji, task nastao konkurentnim create-raceom i pohranjeni task pri čitanju statusa.

Međutim, regresijski test ciklusa 47 izravno je testirao privatni JSON dekoder. Nije zasebno dokazivao da su sva tri javna toka `submit` / `get_status` ostala povezana s ograničenjem. To je konkretna praznina u dokazima, ne utvrđen kvar implementacije.

## 2. Izolirana korekcija — testovi bez produkcijskih promjena

Dodana su četiri regresijska testa:
- prevelik postojeći task odbija se tijekom idempotentne ponovne predaje;
- prevelik task koji se pojavi tijekom konkurentnog create-racea odbija se;
- prevelik pohranjeni task odbija se pri čitanju statusa;
- limit mjeri UTF-8 bajtove, a ne broj Unicode znakova.

Nijedan produkcijski modul, Bridge runtime, ActivationConsumer ili stabilna instalacija nije mijenjana.

## 3. Granice

- Grana je izolirana i bazirana točno na PR #109.
- Nema promjena na `main`, nema mergea.
- Nema lokalne instalacije, stvarne aktivacije, Task Schedulera, Chrome/UIA, lokalnih baza ili modela.
- Bez tajni, plaćenih servisa ili financijskih aktivnosti.

## 4. Verifikacija

Ovaj je commit kandidat za provjeru. Ne proglašava se uspješnim dok Python 3.10–3.14 i Windows CI ne prođu na točnom završnom headu. Hosted CI neće se predstavljati kao dokaz lokalnog Bridge round-tripa.

## 5. Sljedeći korak

Ako CI prođe, zatvoriti ovaj uski testni ciklus bez širenja opsega. Zatim nastaviti neovisni audit samo na temelju novog konkretnog nalaza.
