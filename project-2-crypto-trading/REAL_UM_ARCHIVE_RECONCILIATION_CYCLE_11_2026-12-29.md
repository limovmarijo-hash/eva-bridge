# Projekt 2 — 30-dnevna provjera dostupnih stvarnih USD-M arhiva (ciklus 11)

## Nalaz iz ciklusa 10
Exact-head CI run `52435148581` potvrdio je da su svih pet Python matrix poslova i Windows path-guard prošli. Jedini neuspjeh bio je preuzimanje javne Binance Vision arhive: `BTCUSDT-trades-2026-12-27.zip` vratio je HTTP 404. To je nedostupnost dnevne arhive u trenutku izvođenja, ne greška Decimal reconciler-a.

## Izolirana korekcija
- Zadržati 30 uzastopnih UTC dana, ali pomaknuti prozor na 2026-11-27 do 2026-12-26.
- Ne preskakati pojedinačne nedostajuće arhive i ne prihvaćati nepotpunu seriju.
- I dalje preuzeti 120 ZIP arhiva i 120 službenih SHA-256 sidecar datoteka.
- Sve SHA-256 provjere moraju proći prije parsiranja.
- Izvesti svih 60 kombinacija BTCUSDT/SOLUSDT po danu.
- Zadržati `REVIEW_REQUIRED` kao zaseban ishod; ne prikazivati ga kao potpuno usklađivanje.

## Ograničenja
Samo javni read-only Binance Vision arhivi na privremenom GitHub Actions runneru. Bez vjerodajnica, pristupa računu, naloga, sredstava, live tradinga, promjena produkcijske strategije, plaćenih servisa, novih ovisnosti ili lokalnih Lenovo promjena. Projekt 2 ostaje povijesni/PAPER-only. Provjera integriteta podataka nije dokaz profitabilnosti ni prednosti strategije.

## Verifikacija
Promjena ove evidencije pokreće isti CI workflow kao i promjena reconciler-a. Ovaj ciklus je kandidat za provjeru. Potrebni su exact-head CI, svih 120 SHA-256 provjera i svih 60 izvještaja. Ako ijedna arhiva nije dostupna, ciklus mora ostati neuspješan i prijaviti točan URL. Draft only; bez promjena na main i bez mergea.
