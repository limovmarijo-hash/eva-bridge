# Projekt 4 — Spiralni sustav napretka Eve, ciklus 123

Datum: 2026-12-29  
Polazna točka: PR #305 / ciklus 122, HEAD `10eeed9a8c108ecd8d9f0a5f009b15770ca7d74c`.

## Novo izolirano područje

Pregled Windows stvaranja privremene datoteke pokazao je da se početni `os.fstat(fd)` izvršava nakon `tempfile.mkstemp`, ali prije glavnog zaštitnog bloka. Ako identitetsko očitanje ne uspije, početni descriptor ostaje otvoren.

## Korekcija

Ako početni `os.fstat` podigne iznimku, pokušava se zatvoriti descriptor koji je upravo vratio `mkstemp`. Izvorna pogreška pregleda identiteta ostaje primarna ako zatvaranje podigne običnu iznimku ili drugu `BaseException`. `KeyboardInterrupt`, `SystemExit` i `GeneratorExit` i dalje se propagiraju.

Putanja privremene datoteke namjerno se ne briše: nakon neuspjeha ne uvodi se path-based cleanup koji bi mogao obrisati zamijenjenu datoteku. Staging installer pin za `response_temp_file.py` ažuriran je na točan novi blob SHA `c8a5d7201fe6b10f6a3b65700606b442cc8e2bfa`; integritet pina mora biti potvrđen CI testom.

## Regresijski test

Windows-only test simulira:
- neuspjeh početnog `os.fstat`;
- točno jedan pokušaj zatvaranja početnog descriptora;
- sekundarne RuntimeError/BaseException, koji ne smiju prikriti primarnu OSError;
- KeyboardInterrupt/SystemExit/GeneratorExit, koji moraju biti propagirani;
- očuvanje privatne datoteke do eksplicitnog čišćenja testnog artefakta.

## Verifikacijski kriteriji

- Python 3.10–3.14.
- Cijeli response-temp testni skup na Windowsu.
- Novi test stvarno izvršen na Windows runneru.
- Postojeći Linux i Windows regresijski testovi ostaju zeleni.
- Nema promjena stabilnog Lenovo runtimea, Bridgea, aktivacije, Task Schedulera, baze ili modela.

Draft only; nema mergea u `main`, deploya, tajni, plaćenih servisa ili novih ovisnosti.

## Status

## Exact-head verification — 2026-12-29

- Cycle-specific workflow run `52611844597`: all 6 jobs passed (Python 3.10–3.14 and Windows).
- Windows log explicitly includes `test_initial_fstat_failure_closes_descriptor_and_preserves_error_precedence`; the full response-temp suite ran 33 tests with 5 expected platform skips.
- Portable-core workflow run `52611844713`: all 6 jobs passed (Python 3.10–3.14 and PowerShell syntax).
- The staging installer source-blob integrity test passed after the `response_temp_file.py` pin was updated to `c8a5d7201fe6b10f6a3b65700606b442cc8e2bfa`.
- Python portable-core logs reported 408 tests; no local Lenovo deployment was performed.

The verified code head is `d173c844ad852768015a86a1a932be082152b6ac`. This is hosted CI evidence only, not a local runtime test.
