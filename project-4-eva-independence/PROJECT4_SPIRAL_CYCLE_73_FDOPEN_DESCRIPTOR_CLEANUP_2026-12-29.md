# Projekt 4 — Spiralni ciklus 73: zatvaranje descriptor-a kada fdopen ne uspije

Datum: 2026-12-29 (Europe/Zagreb)
Polazna točka: PR #144 / ciklus 72, test cleanup-a nakon `os.fsync` pogreške.

## 1. Neovisni nalaz

Pregled `Relay.import_gpt_responses` otkrio je rubni resursni slučaj: `tempfile.mkstemp` vraća otvoreni file descriptor, a izraz `os.fdopen(fd, ...)` nalazi se unutar cleanup bloka. Ako sam `os.fdopen` baci prije nego što vrati file object/context manager, descriptor potencijalno ostaje otvoren iako se pokušava ukloniti privremena datoteka.

## 2. Izolirana promjena

- Dodan regresijski test koji bilježi descriptor i putanju stvarne privremene datoteke.
- Prisiljava `os.fdopen` da baci `OSError`.
- Provjerava da se descriptor zatvorio, privremena datoteka uklonila i finalni inbox target nije nastao.
- Test namjerno bilježi stanje prije čišćenja fixturea kako ne bi sakrio eventualno curenje resursa.

## 3. Granice

- Test-only u ovoj prvoj fazi; produkcijski kod nije mijenjan.
- Očekuje se da test otkrije eventualni descriptor leak prije korekcije.
- Bez promjena na `main`, bez mergea, stabilnog runtimea, instalera ili aktivacije.
- Sintetički filesystem i mock Git; ne dokazuje Lenovo runtime.

## 4. Verifikacija

Čeka se hosted CI na točnom PR headu. Ako test potvrdi leak, sljedeći izolirani korak bit će najmanja moguća korekcija zatvaranja descriptor-a uz ponovnu provjeru svih testova.
