# Project 4 — Spiralni sustav napretka Eve, ciklus 119

Datum: 2026-12-29  
Polazna grana: research/project4-baseexception-rename-cleanup-cycle118-2026-12-29  
Polazni commit: 56a8adfa2ab18ef3bd1076cc25154ac9c0f3d7e8

## Novo izolirano područje

Ciklusi 117–118 pokrili su BaseException tijekom Windows cleanup rename/disposition operacija. Statički pregled susjedne publish putanje otkrio je zaseban slučaj: objava može završiti NTSTATUS pogreškom, a zatvaranje direktorijskog handlea u finally bloku može istodobno podići BaseException.

Postojeći kod čuva primarnu publish iznimku kada CloseHandle vrati neuspjeh ili podigne obični Exception, ali ne i kada podigne BaseException. Sekundarna iznimka tada maskira izvorni uzrok objave.

## Uska korekcija

- U finally bloku _publish_windows uhvatiti BaseException iz zatvaranja direktorijskog handlea.
- Ako je publish iznimka već aktivna, sačuvati je i ne dopustiti da je sekundarni close kvar zamijeni.
- Ako publish nije prethodno pao, BaseException iz CloseHandle i dalje se propagira.
- KeyboardInterrupt, SystemExit i GeneratorExit ne smiju se potisnuti ni kada postoji primarna publish iznimka.
- Ne mijenjati rename/disposition cleanup, putanje, sigurnosne granice ni protokol objave.

## Regresijski test

Windows test koristi stvarni direktorijski handle i stvarni CloseHandle, koji se poziva jednom i zatvara handle prije simuliranog BaseException. NtSetInformationFile vraća kontrolirani STATUS_INVALID_PARAMETER.

Zahtjevi:
- propagira se izvorna OSError iz NtSetInformationFile, ne sekundarni BaseException;
- direktorijski handle zatvara se točno jednom;
- objava nije označena uspješnom, a ciljna datoteka ne nastaje;
- privatna izvorna datoteka i njezin payload ostaju netaknuti;
- naknadni cleanup uspijeva i uklanja samo privatnu datoteku.

## Verifikacijski kriterij

Točan HEAD mora proći postojeći Project 4 CI na Pythonu 3.10–3.14 i Windows/PowerShell. Windows log mora pokazati izvršavanje novog testa. Sačuvati sve cikluse 117–118.

## Zaštitne granice

Draft only. Bez mergea u main, lokalne Lenovo instalacije ili promjena stabilnog Bridgea, aktivacije, Task Schedulera, baza ili modela. Bez novih ovisnosti, plaćenih servisa, tajni ili financijskih aktivnosti.

## Exact-head verification — 2026-12-29

- Final code head: `2f6e4794aa283a79930a084ccc15447cf190aa4a`; final PR head after installer/docs: `ff97db659127176bfd97bfd387d99416c375bea9`.
- Project 4 run `52602935849`: all six jobs passed (Python 3.10–3.14 and Windows/PowerShell).
- Windows log confirms `test_base_exception_from_directory_close_does_not_mask_publication_error` passed and the existing `test_process_interrupt_during_close_is_not_suppressed_by_publication_error` also passed; 29 response-temp tests ran.
- Staging installer now pins the exact reviewed source commit and response_temp_file.py blob; all three installer source blob pins were independently checked.
- No local Lenovo deployment or stable runtime change.

## Next step

Continue only with untested publish/cleanup exception boundaries; do not repeat already verified cases.
