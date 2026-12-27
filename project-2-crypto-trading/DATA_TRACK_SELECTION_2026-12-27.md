# Project 2 — odluka o izboru tržišnih podataka
Datum: 2026-12-27
Grana: `research/project2-evidence-and-other-income-2026-12-27`
Status: metodološka odluka; nijedna nova arhiva nije preuzeta ni verificirana ovim zapisom.

## Zašto je ova odluka potrebna

U dosadašnjim zapisima pojavljuju se dvije različite vrste podataka:
- Binance Spot mjesečni Kline ZIP arhive, za koje je izrađen `BINANCE_ARCHIVE_INTEGRITY_PROTOCOL_2026-12-27.md`.
- Binance USD-M dnevni aggTrades i sinkronizirani podaci order booka, potrebni za istraživanje agresivnog toka naloga, OFI-ja, micropricea i izvršenja.

To nisu zamjenjivi skupovi podataka. Uspješna provjera Spot Kline arhive ne potvrđuje integritet, potpunost ni vremensku sinkronizaciju USD-M trgovina ili order booka.

## Odabir prema istraživačkom pitanju

### A. Primarni put: USD-M aggTrades + L2 order book

Za trenutačnu hipotezu signed aggressive trade flow + order-flow imbalance + microprice, primarni istraživački put mora sadržavati:
1. USD-M aggTrades s agregatnim ID-jevima, vremenima, cijenom, količinom i buyer-maker zastavicom.
2. L2 snapshot i delta događaje iz istog tržišta i razdoblja, uz provjeru sequence/update ID kontinuiteta.
3. Dokumentiranu vremensku sinkronizaciju, jedinice vremenskih oznaka i pravila latencije.
4. SHA-256 provjeru arhiva gdje službeni sidecar postoji, CRC/parsiranje, broj redaka, raspon ID-jeva, duplikate, monotoničnost i dijagnostiku rupa.
5. Manifest po datoteci i status koji nikada ne promiče neprovjerene podatke u VERIFIED.

AggTrades sami po sebi ne dokazuju L2 OFI, microprice, red čekanja ni vjerojatnost maker fill-a. Ako odgovarajući L2 podaci nisu dostupni i provjerljivi, istraživanje se mora ograničiti na trade-flow značajke i ne smije tvrditi da mjeri OFI ili maker izvršenje.

### B. Sekundarni put: Spot mjesečni Kline

Spot 1h Kline arhive korisne su za:
- jednostavne bazne usporedbe i vremenski kontekst;
- provjeru OHLCV parsera i kalendarske pokrivenosti;
- grube volatilnostne/regimske opise.

One nisu zamjena za trade-level tok naloga ili L2 knjigu. Postojeći Spot protokol ostaje valjan za taj uži opseg i ne treba ga brisati ili mijenjati.

## Trenutačni dohvat — 2026-12-27

Pokušano je dohvatiti četiri službena Binance checksum URL-a kroz dostupno web sučelje:
- USD-M BTCUSDT aggTrades za 2026-12-26;
- USD-M SOLUSDT aggTrades za 2026-12-26;
- Spot BTCUSDT 1h Kline za 2026-11;
- Spot SOLUSDT 1h Kline za 2026-11.

Sva četiri zahtjeva vratila su pogrešku pristupa u ovom izvršnom sučelju prije prikaza sadržaja checksum datoteke. To ne dokazuje da Binance nema datoteke, da je server nedostupan svim klijentima ili da je arhiva neispravna. To je ograničenje trenutačnog načina dohvaćanja.

Rezultat ovog pokušaja:
- nijedan checksum tekst nije očitan;
- nijedan ZIP nije preuzet;
- nije izračunat lokalni SHA-256;
- nije provjeren CRC, struktura, raspon ID-jeva ni vremenska pokrivenost;
- nijedan skup podataka nema status VERIFIED.

## Gateovi prije analize

1. Ne pokretati backtest, markout, PnL ili strategijsko rangiranje na temelju samo dostupnog URL-a ili neprovjerenog ZIP-a.
2. Ne popunjavati nedostajuće redove interpolacijom i ne zaključivati da nedostupnost alata znači nedostajuću arhivu.
3. Ne spajati Spot i USD-M podatke bez zasebno dokumentiranog tržišta, vremenskih jedinica i vremenske sinkronizacije.
4. Ne tvrditi OFI, microprice ili maker-fill rezultate bez odgovarajućih L2 snapshot/delta podataka i validirane rekonstrukcije knjige.
5. Nakon što se podaci verificiraju, prvo izvesti manifest i dijagnostiku pokrivenosti; tek potom odabrati mali, vremenski usklađen uzorak za reprodukcijski test.
6. Zadržati PAPER-only režim. Nema stvarnih naloga, API ključeva s trgovačkim ovlastima ni prijenosa sredstava.

## Sljedeći konkretan korak

Prvo uspostaviti ponovljiv lokalni ingest i manifest za jedan zatvoreni dan BTCUSDT i SOLUSDT USD-M aggTrades, uz odgovarajući L2 izvor. Ako L2 izvor ne može dokazati kontinuitet i pokrivenost, zabilježiti ograničenje i ne širiti tvrdnje. Spot Kline pilot može se provoditi zasebno kao parser/coverage baseline, ali ne smije zamijeniti primarni order-flow dataset.

## Zaključak

Ova odluka uklanja metodološku dvosmislenost između Spot Kline i USD-M order-flow istraživanja. Ne donosi tržišni rezultat, ne potvrđuje arhive i ne mijenja nijednu postojeću strategiju ili PAPER postavku.
