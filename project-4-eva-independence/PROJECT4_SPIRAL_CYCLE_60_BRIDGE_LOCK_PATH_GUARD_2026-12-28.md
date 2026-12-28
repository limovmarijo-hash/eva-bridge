# Projekt 4 — Spiralni sustav napretka Eve, ciklus 60

Datum: 2026-12-28 (Europe/Zagreb)
Polazna točka: ciklus 59 / PR #123, head `19a2547ea508ece4fd41bbb956c5bced86ef1735`
Radna grana: `research/project4-bridge-lock-path-guard-cycle60-2026-12-28`

## 1. Neovisni nalaz

Pregled `acquire_lock` otkrio je da se roditeljski direktorij lock datoteke nije provjeravao na symlink/junction preusmjeravanje. Postojeća lock putanja mogla je biti symlink ili direktorij; čitanje neispravnog lock sadržaja zatim je pokušavalo brisati i rekurzivno ponovno stvarati lock, što je za direktorij moglo izazvati ponavljanu rekurziju. Stale-lock uklanjanje također nije provjeravalo je li datoteka zamijenjena tijekom provjere PID-a.

## 2. Izolirana korekcija

- Odbiti symlink/junction roditeljski direktorij i provjeriti njegovu razriješenu lokaciju.
- Odbiti symlink/junction lock datoteku i ne-regularnu putanju.
- Fail-closed postupati s nečitljivim lockovima i PID-ovima za koje se ne može pouzdano potvrditi da su stale.
- Usporediti `lstat` identitet/veličinu/vrijeme izmjene prije uklanjanja stale locka.
- Sačuvati postojeće `O_CREAT | O_EXCL` stvaranje locka.
- Dodati regresije za parent symlink/junction, leaf symlink, directory leaf, stale/active lock, PID izvan OS raspona i promjenu datoteke tijekom stale provjere.
- Ažurirati staging installer na immutable Bridge commit/blob.

## 3. Granice

- Naslagano na PR #123; nema promjena na `main` i nema mergea.
- Samo lock acquisition, testovi, installer pin i evidencija.
- Ne mijenjati aktivacijski raspored, Bridge runtime instalaciju ili Project 2.
- Bez tajni, plaćenih servisa, novih ovisnosti ili financijskih aktivnosti.

## 4. Verifikacija

- Bridge source commit: `8b8372e4f360b05b78b37145af7bc231f2c4abd4`.
- Bridge blob: `b01228d3681fae9d0a035a24ce109395dc2652c6`.
- Installer je pin-an na taj immutable commit/blob.
- Završni code/test head: `f3d5f52d6236a18fba270ad73cf0c7a5a25f76e6`.
- Testovi provjeravaju da se linked/non-regular lock putanje ne koriste, da se zamijenjeni lock ne briše i da se PID izvan OS raspona tretira kao stale. Health summary i test agregiranja child unittest izlaza izolirani su od sporih Windows WMI/subprocess poziva kako bi testovi ostali deterministički.
- Prvi CI pokušaj na Windows runneru prekinut je tijekom WMI poziva, a drugi tijekom child subprocess starta u testovima koji provjeravaju samo sažetak rezultata. Oba su testna ulaza deterministički izolirana; završni exact-head CI ponovno se provjerava. Hosted CI ne dokazuje Lenovo runtime round-trip.

**Status:** Draft; čeka exact-head CI.
