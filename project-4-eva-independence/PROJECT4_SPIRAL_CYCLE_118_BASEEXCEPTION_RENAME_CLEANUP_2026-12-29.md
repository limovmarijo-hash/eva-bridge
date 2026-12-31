# Project 4 — Spiralni sustav napretka Eve, ciklus 118

Datum: 2026-12-29  
Polazna grana: research/project4-baseexception-disposition-cleanup-cycle117-2026-12-29  
Polazni commit: f3f774a73c1e2176928303ff392c39b86032a252

## Novo izolirano područje

Ciklus 117 potvrđuje propagiranje izravnog BaseException iz FileDispositionInfoEx nakon uspješnog handle-bound renamea u tombstone. Preostala susjedna granica je iznimka tijekom samog FileRenameInfoEx poziva, prije nego što je privatna datoteka premještena.

## Izolirani test

- Izraditi stvarni Windows response privremeni objekt s poznatim payloadom.
- Omotati stvarni SetFileInformationByHandle poziv tako da izravni BaseException nastane samo za FileRenameInfoEx (information class 22).
- Zahtijevati propagiranje iznimke, točno jedan os.close poziv i idempotentan drugi cleanup poziv.
- Potvrditi da je izvorna privatna putanja i dalje prisutna s nepromijenjenim bajtovima.
- Potvrditi da nije nastao tombstone i da direktorij sadrži samo izvornu privatnu datoteku.
- Test-only; bez promjene produkcijskog koda i bez path-based fallbacka.

## Zaštitne granice

- Nastavak na zasebnoj grani izvedenoj iz provjerenog Spiral ciklusa 117.
- Bez mergea u main, bez lokalne Lenovo instalacije i bez promjena stabilnog Bridgea, aktivacije, Task Schedulera, baza ili modela.
- Bez plaćenih servisa, novih ovisnosti, tajni ili financijskih aktivnosti.

## Verifikacijski kriterij

Zahtijevati točan-head CI na Python 3.10–3.14 i Windows/PowerShell. Windows log mora potvrditi da se novi test stvarno izvršio. Sačuvati ciklus 117, prethodne rename/disposition regresije i sve ranije cleanup testove.

## Sljedeći korak

Ako test prođe, pregledati samo preostale native cleanup granice koje još nisu izravno pokrivene; ne ponavljati već potvrđene slučajeve.
