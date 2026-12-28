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

- Testirani kodni head: `01f7b7435e364d53223c4f967ce22bd5d1a1c383`.
- GitHub Actions run [52371324788](https://github.com/limovmarijo-hash/eva-bridge/actions/runs/52371324788): **SUCCESS, 6/6 jobs**.
- Python 3.10, 3.11, 3.12, 3.13 i 3.14: unit tests i CLI syntax prošli.
- Windows job: Project 4 unit tests (junction coverage) i PowerShell parsing prošli.
- CI je pokrenut na točnom testiranom headu. Naknadna izmjena ovog dokumenta ne mijenja kod koji je testiran.
- Hosted CI nije dokaz lokalnog Bridge round-tripa ili stvarne ChatGPT aktivacije.

## 5. Sljedeći korak

Zadržati ovaj uski testni ciklus bez širenja opsega. Nastaviti neovisni audit samo na temelju novog konkretnog nalaza; ne mijenjati stabilni runtime na temelju hosted CI-a.
