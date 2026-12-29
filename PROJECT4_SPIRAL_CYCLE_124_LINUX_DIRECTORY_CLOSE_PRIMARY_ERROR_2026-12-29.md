# Projekt 4 — Spiralni sustav napretka Eve, ciklus 124

Datum: 2026-12-29  
Polazna točka: PR #306 / ciklus 123, HEAD `1c06da9a23644f2c5355d192d8e139a3eb6e4c80`.

## Novo izolirano područje

Ciklus 123 zatvorio je početni descriptor ako `fstat` nakon `mkstemp` ne uspije. Statički pregled susjednog Linux publication puta pokazao je zasebnu granicu: `linkat` može završiti primarnom pogreškom (npr. postojeće odredište), a `os.close(directory_fd)` u `finally` može podići sekundarnu iznimku i prikriti uzrok odbijene objave.

## Korekcija

Linux directory-fd cleanup sada slijedi već postojeći Windows ugovor:
- sekundarna obična iznimka tijekom zatvaranja ne prikriva aktivnu primarnu publication pogrešku;
- ako nema primarne pogreške, neuspjeh zatvaranja i dalje se propagira;
- `KeyboardInterrupt`, `SystemExit` i `GeneratorExit` tijekom zatvaranja uvijek se propagiraju;
- ne uvodi se ponovni pokušaj zatvaranja ni path-based fallback.

## Regresijski test

Linux-only test koristi stvarni `O_TMPFILE` objekt i postojeće odredište kako bi `linkat` proizveo `FileExistsError`. Zatvaranje directory descriptora zatim se prisilno završava sekundarnim RuntimeError/BaseException ili process-control iznimkom. Test provjerava primarnu pogrešku, propagiranje process-control signala, točno jedan close pokušaj, nepromijenjen postojeći payload i neobjavljeni status.

## Verifikacija

- Portable-core CI na Pythonu 3.10–3.14.
- Linux response-temp testovi, Windows response-temp regresije i PowerShell provjere.
- Točan PR head i Windows/Linux rezultati moraju biti provjereni prije proglašenja uspjeha.

Draft only. Bez mergea u `main`, bez deploya na Lenovo, bez promjena stabilnog Bridgea/aktivacije/Task Schedulera/baze/modela, bez tajni, plaćenih servisa ili novih ovisnosti.
