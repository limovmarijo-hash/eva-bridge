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

## Sljedeći korak

Nakon prolaza provjeriti samo preostale iznimne granice publish/cleanup lifecyclea koje nisu već izravno pokrivene; ne ponavljati potvrđene slučajeve.
