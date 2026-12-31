# Project 4 — Spiralni sustav napretka Eve, ciklus 120

Datum: 2026-12-29  
Polazna grana: `research/project4-publish-close-baseexception-preserve-primary-cycle119-2026-12-29`  
Polazni commit: `1742c04bb0854381b92854d55427c7045e9b17c6`

## Novo izolirano područje

Ciklus 119 pokrio je sekundarnu BaseException pri zatvaranju Windows direktorijskog handlea nakon neuspjeha objave. Statički pregled susjednog puta stvaranja privremene datoteke otkrio je komplementarnu granicu: nakon što se DELETE-capable Windows handle prenese u CRT descriptor, provjera identiteta može pasti, a zatvaranje novog descriptora u obradi pogreške može podići dodatnu iznimku koja prikrije izvorni problem.

## Uska korekcija

- Sačuvati izvornu pogrešku stvaranja/provjere identiteta ako zatvaranje već preuzetog descriptora podigne sekundarnu iznimku.
- I dalje propagirati KeyboardInterrupt, SystemExit i GeneratorExit.
- Ne pokušavati brisati privatnu putanju; zamjena putanje ostaje zaštićena postojećim fail-closed pravilom.
- Ne mijenjati protokol stvaranja, provjeru identiteta, prava handlea ni ponašanje objave.

## Regresijski test

Windows-only test koristi stvarnu privremenu datoteku i stvarne CRT descriptore. Simulira neuspjeh ponovne provjere identiteta nakon preuzimanja handlea, a zatim stvarno zatvara descriptor prije podizanja sekundarne BaseException.

Zahtjevi:
- propagira se izvorna OSError iz provjere identiteta, ne sekundarna BaseException;
- početni i ponovno otvoreni descriptor zatvaraju se svaki točno jednom;
- privatna datoteka ostaje prisutna i neizmijenjena;
- nema path-based brisanja ni dodatnih nuspojava.

## Verifikacijski kriterij

Točan HEAD mora proći postojeći Project 4 CI na Pythonu 3.10–3.14 i Windows/PowerShell. Windows log mora potvrditi izvršavanje novog testa. Sačuvati sve cikluse 117–119.

## Zaštitne granice

Draft only. Bez mergea u main, lokalne Lenovo instalacije ili promjena stabilnog Bridgea, aktivacije, Task Schedulera, baza ili modela. Bez novih ovisnosti, plaćenih servisa, tajni ili financijskih aktivnosti.

## Exact-head verification — 2026-12-29

- Final PR HEAD: `bab1a93e1c765deb7ba90995de1c0ee479b9c4b7`.
- Project 4 portable-core workflow run `52604697073`: all six jobs passed — Python 3.10, 3.11, 3.12, 3.13, 3.14 and Windows/PowerShell.
- Windows log explicitly confirms `test_descriptor_close_base_exception_does_not_mask_creation_error` passed; 30 response-temp tests ran on Windows.
- Python unit-test job also passed the staging installer blob-pin integrity test; 405 tests ran in that job.
- The previous exact-head attempt `52604559375` failed because the regression test incorrectly expected distinct descriptor numbers after the OS reused the closed descriptor number, and because the staging installer retained the previous response-temp blob pin. Both causes were corrected and the new exact-head run passed.
- The installer source commit and response-temp blob pin were updated to the exact reviewed code; the other two pinned source blob hashes were independently confirmed unchanged.
- No local Lenovo deployment or stable runtime change.

## Status

The cycle-120 code, Windows regression and staging-source pins are verified on the exact PR head. Draft only; no merge to `main`, no local deployment, no stable activation or Bridge changes.
