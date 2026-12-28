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

- Bridge source commit: `0dd2cb502fe8fd1dc56e5a1adfd7004e2351eaeb`.
- Bridge blob: `1e3fe1ab747962459d5b325b9d7d9943a913bdb3`.
- Installer je pin-an na taj immutable commit/blob.
- Production Bridge code head: `0dd2cb502fe8fd1dc56e5a1adfd7004e2351eaeb`; final CI workflow head: `c81ea4cfbbfc1c5716f3f333cdae351aacb5567c`.
- Testovi provjeravaju da se linked/non-regular lock putanje ne koriste, da se zamijenjeni lock ne briše i da se PID izvan OS raspona tretira kao stale. Health summary i test agregiranja child unittest izlaza izolirani su od sporih Windows WMI/subprocess poziva kako bi testovi ostali deterministički.
- CI pokušaji otkrili su Windows WMI/subprocess latenciju u testovima sažetka, Windows PermissionError za direktorij na lock file putanji te PowerShell interpolacijsku sintaksnu grešku u novoj exit-code dijagnostici. Testni ulazi i produkcijski Windows error path su ispravljeni; PowerShell zapis je korigiran uporabom `${pattern}`. Dijagnostička Windows test petlja prenesena je i u baznu granu PR #123 (commit `dc0e0092477fc1b45fcfadbb4a39cbcbb3f3fab3`). Novi exact-head CI rezultat za PR #125 još nije potvrđen. Hosted CI ne dokazuje Lenovo runtime round-trip.

**Status:** Draft; čeka exact-head CI.
