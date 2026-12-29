# Project 4 — Spiralni sustav napretka Eve, ciklus 121

Datum: 2026-12-29  
Polazna kontrolna točka: Project 4 cycle 120, PR #298; code commit `dbf3d4139da7ae6f88fbb6058adb491000512ec1`.

## Novo izolirano područje

Cycle 120 štitio je izvorni error kada zatvaranje već preuzetog CRT descriptora podigne sekundarnu iznimku. Susjedna, još nepokrivena grana događa se prije prijenosa vlasništva: `CreateFileW` vrati valjani native handle, `msvcrt.open_osfhandle` ne uspije, a `CloseHandle` pri čišćenju podigne sekundarnu iznimku koja bi inače prikrila primarni conversion error.

## Uska korekcija

- Sačuvati izvornu pogrešku pretvorbe handlea u descriptor ako `CloseHandle` također podigne iznimku.
- I dalje propagirati `KeyboardInterrupt`, `SystemExit` i `GeneratorExit`.
- Ne mijenjati handle access/share flags, način otvaranja, ownership transfer ni identity check.
- Ne brisati privatnu putanju u ovoj pogrešnoj grani.

## Regresijski test

Windows-only test simulira:
1. uspješno dobivanje native handlea;
2. primarni `OSError` iz `msvcrt.open_osfhandle`;
3. sekundarni custom `BaseException` iz `CloseHandle`.

Test zahtijeva da se propagira primarni `OSError`, da se `CloseHandle` pozove točno jednom i da privatna datoteka ostane prisutna i prazna.

## Staging pinovi

Staging installer je ažuriran da preuzima isključivo pregledani source commit `f194605c394421a2761bf65c56e0269656de6f58`. Neovisno su provjerene blob vrijednosti:
- `eva_local_bridge.py`: `8bf0fc28ccb4b3904320d0887ee39bc9aa3104b8`
- `bridge_capabilities.py`: `7f974700f6bbaff7e7c1c3289af40ed6bc9638da`
- `response_temp_file.py`: `d837941b9fd6109e3107cd372c56608fc1ddaf72`

## Verifikacijski kriterij

Require Python 3.10–3.14, Windows execution of the native-handle regression, full response-temp test suite, installer blob-pin integrity and PowerShell parser success.

## Zaštitne granice

Draft only. Bez mergea u `main`, bez lokalne Lenovo instalacije ili promjena stabilnog runtimea, Bridgea, aktivacije, Task Schedulera, baza ili modela. Bez novih ovisnosti, plaćenih servisa ili tajni.


## Exact-head verification — 2026-12-29

- Verified PR code head: `e05bbb579d9d6baa3c3c5fea2294f8a0b9ed2721`.
- Dedicated workflow run `52607381286`: all six jobs passed — Python 3.10–3.14 and Windows.
- Existing Project 4 portable-core workflow run `52607381272`: all six jobs passed — Python 3.10–3.14 and PowerShell syntax.
- Windows log confirms `test_native_handle_close_base_exception_does_not_mask_conversion_error` passed; 31 response-temp tests ran, 5 platform-specific tests skipped as expected.
- Portable-core Python 3.10 log: 406 tests passed; `test_pinned_source_blob_hashes_match_agent_files` passed.
- PowerShell 7 and Windows PowerShell 5.1 syntax checks both passed.
- The staging installer source commit and all three source blob hashes match the immutable files fetched from that exact commit.

The branch remains Draft. No local installation or deployment was performed.
