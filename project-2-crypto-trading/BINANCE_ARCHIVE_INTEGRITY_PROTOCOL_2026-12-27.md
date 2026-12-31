# Projekt 2 — Binance arhive: protokol integriteta i potpunosti
Datum: 2026-12-27
Grana: `research/project2-evidence-and-other-income-2026-12-27`
Status: metodološki protokol; nije potvrda da su BTCUSDT/SOLUSDT arhive preuzete ili verificirane.

## Svrha
Sljedeći korak nakon prethodnog neuspjelog dohvaćanja Binance checksum datoteka jest odvojiti tri tvrdnje koje se ne smiju miješati:
1. datoteka je dostupna;
2. preuzeta datoteka odgovara objavljenom SHA-256 kontrolnom zbroju;
3. sadržaj ima očekivanu vremensku pokrivenost i strukturnu ispravnost.

Samo prolazak sva tri koraka dopušta oznaku VERIFIED za pojedinu arhivu.

## Autoritativni izvor i format
- Koristiti Binance Public Data: https://data.binance.vision/ i službeni opis: https://github.com/binance/binance-public-data
- Za Spot Kline arhive koristiti putanju oblika:
  `data/spot/monthly/klines/{SYMBOL}/{INTERVAL}/{SYMBOL}-{INTERVAL}-{YYYY}-{MM}.zip`
- Uz ZIP očekivati pripadajuću `.CHECKSUM` datoteku. Službeni README opisuje provjeru SHA-256 naredbom `sha256sum -c`.
- Binance navodi da se arhivske datoteke mogu naknadno ažurirati radi ispravka otkrivenih problema. Zato zapisati vrijeme preuzimanja, izvorni checksum i vlastiti SHA-256; ne tretirati URL kao nepromjenjiv identitet sadržaja.
- Spot podaci od 2025-01-01 nadalje koriste vremenske oznake u mikrosekundama. Parser mora prepoznati jedinicu i normalizirati je prije spajanja sa starijim podacima.

## Kontrolni postupak po datoteci
1. Zabilježiti tržište (Spot), simbol, interval, mjesec, UTC raspon, URL ZIP-a i URL checksum datoteke.
2. Dohvatiti checksum sidecar i ZIP. Ako sidecar nije dostupan, zabilježiti `CHECKSUM_UNAVAILABLE`; ne tvrditi da je integritet autoritativno potvrđen.
3. Izračunati SHA-256 lokalno i usporediti s vrijednošću iz sidecara. Neslaganje znači `REJECTED_HASH_MISMATCH`; bez pokušaja tihog popravka.
4. Testirati ZIP CRC i mogućnost čitanja CSV sadržaja.
5. Provjeriti očekivani broj stupaca (Spot Klines: 12), numeričke tipove, valjanost OHLC odnosa, nenegativne volumene i valjane vremenske oznake.
6. Provjeriti strogo rastuće vrijeme otvaranja svijeća, duplikate, rupe u intervalu i granice mjeseca u UTC-u. Za 1h izračunati očekivani broj svijeća prema stvarnom broju sati u kalendarskom mjesecu.
7. Uzorkovati preklapajuće svijeće prema javnom Spot REST market-data endpointu `https://data-api.binance.vision/api/v3/klines`. REST usporedba je dodatna provjera sadržaja, ne zamjena za ZIP checksum.
8. Spremiti manifest s nazivom datoteke, veličinom, vremenom preuzimanja, objavljenim SHA-256, izračunatim SHA-256, brojem redaka, prvim/zadnjim vremenom, brojem duplikata, brojem rupa, CRC rezultatom i statusom.

## Statusi
- `DISCOVERED`: pronađen URL ili zapis arhive; datoteka nije provjerena.
- `DOWNLOADED_UNVERIFIED`: ZIP preuzet, ali checksum ili sadržaj još nisu prošli provjeru.
- `CHECKSUM_UNAVAILABLE`: sidecar nije dostupan; nema autoritativne potvrde integriteta.
- `REJECTED_HASH_MISMATCH`: izračunati SHA-256 ne odgovara sidecaru.
- `REJECTED_CONTENT`: ZIP/CSV/raspon/potpunost ne prolaze provjere.
- `VERIFIED`: checksum, CRC, struktura i vremenska pokrivenost prolaze; manifest je spremljen.

## Početni opseg
Prvi mali pilot treba obuhvatiti po jednu zatvorenu mjesečnu arhivu BTCUSDT i SOLUSDT, Spot, 1h, isti mjesec. Tek nakon uspješnog pilota proširiti raspon. Ne preuzimati sve intervale ili cijelu povijest prije potvrde postupka.

## Metodološke i operativne granice
- Projekt 2 ostaje isključivo PAPER/simulacija: nema stvarnih naloga, trgovanja, prijenosa sredstava ni pristupa korisničkom računu.
- Ne zaključivati profitabilnost iz dostupnosti ili ispravnosti podataka.
- Ne koristiti nepotpune najnovije mjesece kao pune uzorke.
- Binance FAQ za Dataset od 2026-12-21 navodi besplatan pristup za dopuštenu nekomercijalnu uporabu i osobno trgovanje vlastitim sredstvima; komercijalna uporaba izvan tog opsega zahtijeva zasebnu pisanu enterprise licencu. Prije eventualne komercijalizacije alata, podataka ili istraživačkih rezultata potrebno je ponovno provjeriti važeće uvjete i licencu. Ovaj projektni zapis nije pravno mišljenje.

## Dokazna osnova
- Službeni repozitorij i README: https://github.com/binance/binance-public-data
- Službeni Spot market-data endpointi bez API ključa: https://github.com/binance/binance-spot-api-docs/blob/master/faqs/market_data_only.md
- Binance Vision Dataset FAQ, 2026-12-21: https://data.binance.vision/faq.pdf

## Trenutni rezultat
Ovaj commit dokumentira reproducibilan protokol i granice tvrdnji. Nije preuzet nijedan ZIP u ovom koraku; nema vlastitih SHA-256 vrijednosti, potvrđene pokrivenosti ni oznake VERIFIED za BTCUSDT ili SOLUSDT.
