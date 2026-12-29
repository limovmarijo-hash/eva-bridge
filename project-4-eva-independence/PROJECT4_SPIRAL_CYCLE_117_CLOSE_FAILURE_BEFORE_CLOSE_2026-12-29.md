# Project 4 — Spiralni sustav napretka Eve, ciklus 117

Datum: 2026-12-29  
Polazna grana: `research/project4-baseexception-cleanup-close-cycle116-2026-12-29`  
Polazni commit: `c164fc8c3fa610a9cd96f0aa414d9d4dd926e9c1`

## Novo izolirano područje

Ciklus 116 potvrđuje da se cleanup ne ponavlja kada `os.close` stvarno zatvori deskriptor pa zatim podigne `BaseException`. Statički pregled `ResponseTempFile.cleanup()` pokazuje zasebnu granu: `os.close` može podići `OSError` prije nego što je deskriptor zatvoren.

Implementacija namjerno označi objekt zatvorenim prije pokušaja zatvaranja i ne pokušava ponovno, jer nakon pogreške stanje deskriptora može biti dvosmisleno, a ponovni close numerički ponovno iskorištenog deskriptora bio bi opasan.

## Izolirani test

- Koristiti stvarni Linux O_TMPFILE objekt, objaviti poznati payload i sačuvati ciljnu datoteku.
- Zamijeniti `os.close` funkcijom koja podigne `OSError` prije stvarnog zatvaranja.
- Zahtijevati propagiranje iznimke, samo jedan pokušaj kroz `cleanup()`, `closed == True` i `False` pri drugom pozivu.
- Potvrditi da objavljeni bajtovi ostaju netaknuti.
- Nakon provjere izravno zatvoriti stvarni deskriptor pomoću spremljene funkcije kako test ne bi ostavio curenje resursa.
- Test-only; bez promjene produkcijskog koda.

## Zaštitne granice

- Zasebna grana izvedena iz potvrđenog ciklusa 116.
- Bez mergea u `main`, bez instalacije na Lenovo i bez promjena stabilnog Bridgea, aktivacije, Task Schedulera, baza ili modela.
- Bez plaćenih servisa, novih ovisnosti, tajni ili financijskih aktivnosti.

## Verifikacija

Zahtijevati točan-head Python 3.10–3.14 i Windows/PowerShell CI, uz potvrdu da Linux-only test bude ispravno preskočen na Windowsu. Sačuvati sve potvrđene regresije ciklusa 105–116.

## Sljedeći korak

Ne širiti cleanup testove dalje bez novog konkretnog stanja resursa koje nije već pokriveno. Ovaj ciklus treba zaključiti razlikovanje neuspjeha prije stvarnog close poziva od iznimke nakon uspješnog close poziva.
