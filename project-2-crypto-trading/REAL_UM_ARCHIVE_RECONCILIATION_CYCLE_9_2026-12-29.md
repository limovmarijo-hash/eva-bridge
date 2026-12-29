# Projekt 2 — 14-dnevna provjera stvarnih USD-M arhiva (ciklus 9)

## Opseg
Proširiti potvrđenu sedmodnevnu BTCUSDT/SOLUSDT raw-trades naspram dnevnih Kline usporedbu na 14 uzastopnih UTC dana: 2026-12-09 do 2026-12-22.

## Metoda
- Preuzeti dnevne Binance USD-M Futures raw-trades i 1d Kline ZIP arhive za BTCUSDT i SOLUSDT.
- Preuzeti i provjeriti objavljene SHA-256 sidecar datoteke prije parsiranja (56 ZIP arhiva i 56 sidecar datoteka).
- Pokrenuti postojeći Decimal reconciler zasebno za svih 28 kombinacija simbola i dana.
- Zabilježiti status, raw/Kline broj trgovina, točne base/quote volumene i razlike.
- Zadržati REVIEW_REQUIRED kao zaseban i vidljiv ishod; ne prikazivati ga kao potpuno usklađivanje.

## Ograničenja
Samo javni, read-only Binance Vision arhivi na privremenom GitHub Actions runneru. Bez vjerodajnica, pristupa računu, naloga, sredstava, promjena produkcijske strategije, plaćenih servisa, novih ovisnosti ili promjena lokalnih Lenovo datoteka. Projekt 2 ostaje povijesni/PAPER-only. Provjera integriteta podataka nije dokaz profitabilnosti ni prednosti strategije.

## Verifikacija
Exact-head CI pending. Očekuje se 7 poslova: pet Python verzija, Windows path guard i stvarna 14-dnevna arhivska usporedba. Rezultati i svih 56 SHA-256 provjera moraju biti pregledani prije potvrde uspjeha. Draft only; bez promjena na main i bez mergea.
