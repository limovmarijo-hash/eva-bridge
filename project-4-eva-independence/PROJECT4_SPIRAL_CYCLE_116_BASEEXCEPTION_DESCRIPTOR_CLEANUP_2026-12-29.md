# Project 4 — Spiralni sustav napretka Eve, ciklus 116

Datum: 2026-12-29  
Polazna grana: \`research/project4-propagate-control-interrupt-during-close-cycle115-2026-12-29\`  
Polazni commit: \`fb3ca21a889a4bcc5e3b60874b3f198939fcbe8a\`

## Novo izolirano područje

Ciklusi 111 i 115 pokrivaju idempotentnost zatvaranja deskriptora nakon običnog \`OSError\` te prosljeđivanje \`BaseException\` iz Windows directory-handle close putanje. Ostaje zasebna granica: \`ResponseTempFile.cleanup()\` mora ostati idempotentan i kada se iz \`os.close(self.fd)\` nakon stvarnog zatvaranja deskriptora propagira iznimka koja nije izvedena iz \`Exception\`.

## Izolirani test

- Izraditi stvarni privremeni response objekt i objaviti poznati payload u testni inbox.
- Izvršiti stvarno platformno čišćenje privatne veze (Linux anonymous temporary file ili Windows handle-bound cleanup).
- Omotati \`os.close\` tako da prvo stvarno zatvori deskriptor, a zatim podigne izravni \`BaseException\`.
- Zahtijevati propagiranje iznimke, \`closed == True\`, samo jedan pokušaj zatvaranja i \`False\` pri drugom pozivu \`cleanup()\`.
- Potvrditi da objavljena datoteka i njezini bajtovi ostaju netaknuti te da Windows privatna putanja više ne postoji.
- Test-only; bez promjene produkcijskog koda.

## Zaštitne granice

- Nastavak isključivo na zasebnoj grani izvedenoj iz Spiral ciklusa 115.
- Bez mergea u \`main\`, bez instalacije na Lenovo i bez promjena stabilnog Bridgea, aktivacije, Task Schedulera, baza ili modela.
- Bez plaćenih servisa, novih ovisnosti, tajni ili financijskih aktivnosti.

## Neovisna provjera

Točan head mora proći Python 3.10–3.14, Windows response-temp regresije i PowerShell provjere. Windows log mora potvrditi stvarno izvršavanje novog testa. Sačuvati postojeće cikluse 105–115.

## Sljedeći korak

Ako test prođe, sljedeći ciklus treba biti usmjeren na još nepokrivene kombinacije zatvaranja i cleanup-a samo ako statički pregled pronađe konkretnu novu granicu; ne ponavljati već potvrđene close-after-success slučajeve.
