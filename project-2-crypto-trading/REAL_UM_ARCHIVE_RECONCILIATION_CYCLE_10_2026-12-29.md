# Projekt 2 — 30-dnevna provjera stvarnih USD-M arhiva (ciklus 10)

## Opseg
Proširiti potvrđenu 14-dnevnu BTCUSDT/SOLUSDT raw-trades naspram dnevnih Kline usporedbu na 30 uzastopnih UTC dana: 2026-11-27 do 2026-12-26.

## Metoda
- Preuzeti dnevne Binance USD-M Futures raw-trades i 1d Kline ZIP arhive za BTCUSDT i SOLUSDT.
- Preuzeti i provjeriti objavljene SHA-256 sidecar datoteke prije parsiranja: 120 ZIP arhiva i 120 sidecar datoteka.
- Pokrenuti postojeći Decimal reconciler zasebno za svih 60 kombinacija simbola i dana.
- Zabilježiti status, raw/Kline broj trgovina, točne base/quote volumene i razlike.
- Zadržati REVIEW_REQUIRED kao zaseban ishod; ne prikazivati ga kao potpuno usklađivanje.

## Ograničenja
Samo javni read-only Binance Vision arhivi na privremenom GitHub Actions runneru. Bez vjerodajnica, pristupa računu, naloga, sredstava, promjena produkcijske strategije, plaćenih servisa, novih ovisnosti ili promjena lokalnih Lenovo datoteka. Projekt 2 ostaje povijesni/PAPER-only. Provjera integriteta podataka nije dokaz profitabilnosti ni prednosti strategije.

## Korekcija opsega
Prvi pokušaj 2026-12-29 nije mogao preuzeti BTCUSDT arhivu za 2026-12-27 (HTTP 404); preuzimanje je stalo prije checksum provjera i parsiranja. Zato je prozor pomaknut dva dana unatrag na posljednjih 30 dovršenih UTC dana, 2026-11-27 do 2026-12-26. Time se ne mijenja broj uzoraka ni metoda.

## Verifikacija
Exact-head CI, svih 120 SHA-256 provjera i svih 60 izvještaja moraju biti pregledani prije potvrde uspjeha. Draft only; bez promjena na main i bez mergea.
