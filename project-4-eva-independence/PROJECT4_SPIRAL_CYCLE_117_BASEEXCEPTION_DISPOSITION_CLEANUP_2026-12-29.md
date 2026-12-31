# Project 4 — Spiralni sustav napretka Eve, ciklus 117

Datum: 2026-12-29  
Polazna grana: research/project4-baseexception-cleanup-close-cycle116-2026-12-29  
Polazni commit: c164fc8c3fa610a9cd96f0aa414d9d4dd926e9c1

## Novo izolirano područje

Ciklusi 115–116 potvrđuju prosljeđivanje BaseException iz Windows directory-handle close putanje i iz descriptor close putanje nakon stvarnog zatvaranja. Statički pregled cleanup_windows() otkrio je još jednu odvojenu granicu: Windows handle-bound rename u tombstone uspije, ali se BaseException dogodi pri FileDispositionInfoEx pozivu.

## Izolirani test

- Izraditi stvarni Windows privremeni response objekt s poznatim payloadom.
- Dopustiti stvarni SetFileInformationByHandle rename (FileRenameInfoEx) u tombstone.
- Omotati samo FileDispositionInfoEx poziv tako da podigne izravni BaseException.
- Zahtijevati propagiranje iznimke, zatvoren deskriptor, samo jedan os.close poziv i idempotentan drugi cleanup poziv.
- Potvrditi da izvorna privatna putanja više ne postoji, da je točno jedan tombstone ostao s netaknutim payloadom te da nema path-based unlink fallbacka.
- Test-only; bez promjene produkcijskog koda.

## Zaštitne granice

- Nastavak isključivo na zasebnoj grani izvedenoj iz Spiral ciklusa 116.
- Bez mergea u main, bez instalacije na Lenovo i bez promjena stabilnog Bridgea, aktivacije, Task Schedulera, baza ili modela.
- Bez plaćenih servisa, novih ovisnosti, tajni ili financijskih aktivnosti.

## Neovisna provjera

Točan head mora proći puni Project 4 CI na Python 3.10–3.14, Windows response-temp testove i PowerShell provjere. Windows log mora potvrditi izvršavanje novog testa. Sačuvati cikluse 105–116.

## Sljedeći korak

Ako test prođe, ponovno pregledati samo preostale native cleanup pozive za zasebne, dokazive BaseException granice; ne ponavljati već potvrđene rename, disposition i close slučajeve.
