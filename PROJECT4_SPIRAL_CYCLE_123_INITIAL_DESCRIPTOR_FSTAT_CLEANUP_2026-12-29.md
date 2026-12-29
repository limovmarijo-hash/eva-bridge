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

Izolirana korekcija i regresijski test dodani su na granu ciklusa 123. Uspjeh nije potvrđen dok se ne završe i pregledaju točni CI poslovi.
