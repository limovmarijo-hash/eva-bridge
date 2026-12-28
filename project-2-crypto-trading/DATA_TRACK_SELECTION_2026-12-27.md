# Project 2 — odluka o izboru tržišnih podataka i status validacije
Datum ažuriranja: 2026-12-28  
Grana: research/project2-data-ingest-2026-12-28  
Status: USD-M aggTrades za 2026-12-24, 2026-12-25 i 2026-12-26 imaju neovisnu Kline potvrdu volumena; sva tri dana prošla su strukturnu validaciju. Dostupni bookDepth je postotna dubinska agregacija, ne puna L2 knjiga.

## Zašto je ova odluka potrebna

U istraživanju se pojavljuju dvije različite vrste podataka:
- Binance Spot mjesečni Kline ZIP arhive, korisne za OHLCV baseline i kalendarsku pokrivenost.
- Binance USD-M Futures dnevni aggTrades i dubinski podaci, potrebni za opis agresorskog toka i eventualno grube dubinske kontekste.

To nisu zamjenjivi skupovi. Uspješna provjera Spot Kline arhive ne potvrđuje integritet USD-M trgovina ili order booka.

## Odabir prema istraživačkom pitanju

### A. Trenutačno potvrđeni put: USD-M aggTrades + ograničeni bookDepth

AggTrades omogućuje opis agresorskog toka preko ispravne interpretacije is_buyer_maker. Sam po sebi ne dokazuje L2 OFI, microprice, red čekanja ni vjerojatnost maker fill-a.

Dostupni Binance bookDepth arhivi sadrže postotne dubinske pojaseve (percentage bands), a ne pune price-level L2 snapshot/delta događaje. Mogu se istraživati kao grubi pokazatelji dubine i asimetrije, ali ne smiju se nazivati rekonstruiranom L2 knjigom, pravim OFI-jem ili micropriceom.

### B. Potrebni elementi za tvrdnje o punom L2/izvršenju

Za stvarni L2 OFI, microprice ili maker-fill analizu i dalje su potrebni:
1. L2 snapshot i delta događaji iz istog tržišta i razdoblja;
2. provjera sequence/update ID kontinuiteta i rekonstrukcije knjige;
3. dokumentirana vremenska sinkronizacija, jedinice vremenskih oznaka i latencija;
4. reprodukcijski test bez lookahead-a.

Ako takav izvor nije dostupan i provjerljiv, istraživanje ostaje ograničeno na trade-flow i eventualno grube postotne dubinske značajke.

## Status podataka — 2026-12-26

### USD-M aggTrades BTCUSDT i SOLUSDT

- službeni checksum sidecar i lokalni SHA-256: podudaranje;
- ZIP CRC: PASS;
- očekivani CSV schema i validacija ID-jeva/vremena: PASS;
- nema agregatnih ID rupa/regresija, vremenskih regresija ni nevaljanih redaka;
- dnevni Kline neovisni cross-check: ukupni base volume, quote volume, taker-buy base volume i taker-buy quote volume podudaraju se točno za oba instrumenta.

Status: STRUCTURE_PASS + VOLUME_RECONCILED za dnevne agregate 2026-12-26. To nije dokaz prediktivne vrijednosti ili profitabilnosti.

### bookDepth BTCUSDT i SOLUSDT

- 2.880 snapshotova po instrumentu za puni UTC dan;
- 12 očekivanih pojaseva u svakom snapshotu;
- bez nedostajućih/višnih pojaseva, duplikata timestamp-band parova, monotoničkih kršenja ili crossed near-mid uzoraka;
- svi intervali između snapshotova unutar 25–35 sekundi; prosjek 29,9993 sekunde, medijan 30 sekundi;
- nema pojaseva s 100 ili manje različitih notional/depth omjera u provedenoj provjeri.

Status: STRUCTURE_PASS za taj jedan dnevni uzorak postotnih pojaseva. Nije puna L2 knjiga i ne otvara mogućnost tvrdnji o pravom OFI-ju/micropriceu.

## Status podataka — 2026-12-24 i 2026-12-25

Četiri dnevna USD-M aggTrades arhiva (BTCUSDT i SOLUSDT za oba dana) prošla su:
- službeni SHA-256 sidecar;
- ZIP CRC;
- očekivani sedmerostupčani CSV schema;
- monotoničnost aggTrade ID-jeva i vremena;
- provjere pozitivne cijene/količine, ispravnog ID raspona i boolean maker zastavice;
- puni raspon prvog/zadnjeg vremena unutar traženog UTC dana;
- nula nevaljanih redaka.

Status: STRUCTURE_PASS + VOLUME_RECONCILED za sva četiri arhiva. Dnevni Kline checksum, ZIP CRC, USD-M header/schema i vremenske granice prošli su; base volume, quote volume, taker-buy base i taker-buy quote podudaraju se točno. Broj Kline trgovina razlikuje se blago od zbroja širina aggTrade underlying ID raspona, što je zabilježeno i ne tretira se kao volumen discrepancy.

Prvi zajednički pokušaj preuzimanja istekao je nakon 240 sekundi; jedan nepotpuni BTCUSDT 2026-12-25 ZIP imao je pogrešan SHA-256 i nije bio valjan ZIP te je odbačen. BTC/SOL 2026-12-24 arhive bile su ispravne, a oba 2026-12-25 arhiva uspješno su ponovno preuzeta u zasebnu mapu i validirana. Neispravna datoteka nije korištena ni prepisana.



## Dodatni uzorak — 2026-12-22

BTCUSDT i SOLUSDT aggTrades arhivi za 2026-12-22 prošli su SHA-256, ZIP CRC, schema, aggTrade-ID kontinuitet, vremenske granice i provjere redaka (STRUCTURE_PASS). BTC arhiv iz prvog pokušaja bio je valjan i ponovno je upotrijebljen; nepotpuni SOL arhiv odbačen je, a samo SOL je ponovno preuzet u zasebnu retry mapu.

Dnevni Kline cross-check:
- SOLUSDT: base volume, quote volume i oba taker-buy volumena podudaraju se točno.
- BTCUSDT: Kline je manji od aggTrades za 3.275 BTC i 157,326.025 USDT; ista razlika pojavljuje se u taker-buy base/quote volumenima. Status je KLINE_REVIEW_REQUIRED, ne VOLUME_RECONCILED.

Uzrok nije dokazan. Zadržati BTC 22.12. kao strukturno valjan, ali ga isključiti iz volumenski usklađenog BTC flow baselinea dok se razlika ne objasni ili formalno modelira kao razlika opsega izvora. Ne prilagođavati količine radi umjetnog podudaranja.

## Dodatni uzorak — 2026-12-23

BTCUSDT i SOLUSDT aggTrades arhivi za 2026-12-23 prošli su SHA-256, ZIP CRC, schema, aggTrade-ID kontinuitet, vremenske granice i provjere redaka (STRUCTURE_PASS).

Dnevni Kline cross-check:
- SOLUSDT: base volume, quote volume i oba taker-buy volumena podudaraju se točno.
- BTCUSDT: Kline je veći od aggTrades za 3.295 BTC i 158,226.559 USDT; ista razlika pojavljuje se u taker-buy base/quote volumenima. Status je KLINE_REVIEW_REQUIRED, ne VOLUME_RECONCILED.

To nije lokalni checksum/ZIP kvar: oba izvora prošla su vlastite checksum i CRC provjere. Uzrok razlike nije dokazan. Binance USD-M Compressed Aggregate Trades dokumentacija navodi da se insurance-fund i ADL trgovine ne agregiraju u aggTrades; to je moguća razlika u opsegu izvora, ali nije dokaz da baš ona objašnjava ovu razliku. Binance Public Data issue #523 također dokumentira nerazjašnjene razlike između USD-M Kline arhiva/REST-a i raw/aggregate trade arhiva na drugom datumu.

Odluka: zadržati BTCUSDT 23.12. kao strukturno valjan, ali ga isključiti iz volumenski usklađenog BTC flow baselinea dok se razlika ne objasni ili formalno modelira kao razlika opsega izvora. Ne prilagođavati količine radi umjetnog podudaranja.

Reference:
- https://developers.binance.com/docs/derivatives/usds-margined-futures/market-data/rest-api/Compressed-Aggregate-Trades-List
- https://github.com/binance/binance-public-data/issues/523

## Sekundarni put: Spot mjesečni Kline

Spot 1h Kline arhive ostaju korisne za:
- jednostavne bazne usporedbe i vremenski kontekst;
- provjeru OHLCV parsera i kalendarske pokrivenosti;
- grube volatilnostne/regimske opise.

Nisu zamjena za trade-level tok naloga ili L2 knjigu. Postojeći Spot protokol ostaje zaseban i ne treba ga brisati ili mijenjati.

## Gateovi prije analize

1. Ne pokretati backtest, markout, PnL ili strategijsko rangiranje na temelju samo URL-a ili neprovjerenog ZIP-a.
2. Ne popunjavati nedostajuće redove interpolacijom i ne zaključivati da nedostupnost alata znači nedostajuću arhivu.
3. Ne spajati Spot i USD-M podatke bez zasebno dokumentiranog tržišta, vremenskih jedinica i vremenske sinkronizacije.
4. Ne tvrditi OFI, microprice ili maker-fill rezultate bez odgovarajućih L2 snapshot/delta podataka i validirane rekonstrukcije knjige.
5. Nakon validacije prvo izvesti manifest i dijagnostiku pokrivenosti; tek potom odabrati vremenski usklađen uzorak za reprodukcijski test.
6. Zadržati PAPER-only režim. Nema stvarnih naloga, API ključeva s trgovačkim ovlastima ni prijenosa sredstava.

## Sljedeći konkretni koraci

1. Dovršiti aggTrades za 2026-12-21 i 2026-12-20, jedan simbol po jednom, kako bi se kompletirao sedmodnevni uzorak 20–26 za BTCUSDT i SOLUSDT. Dani 22 i 23 već su strukturno validirani; BTC cross-check za oba dana ostaje KLINE_REVIEW_REQUIRED, a SOL je VOLUME_RECONCILED.
2. Koristiti već validiranu sedmodnevnu 1m Kline seriju kao neovisnu referencu cijene/povrata; ne pokušavati tvrditi da su 1m barovi rekonstruirani iz aggTrades identični.
3. Tek nakon dovršetka svih aggTrades dana izgraditi deskriptivni, vremenski usklađen trade-flow baseline i testirati ga bez lookahead-a; sedam dana i dalje nije dovoljno za zaključak o edgeu.
4. Proučiti dostupnost pravog L2 snapshot/delta izvora odvojeno; ako nije dostupan, zadržati ograničenja i ne simulirati OFI/microprice iz percentage bands.
5. Sačuvati ponovljivost: za svaki dodatni dan checksum, ZIP CRC, schema, vremenske granice i dnevni volumen/taker-buy cross-check.

## Zaključak

Prva tri dnevna USD-M aggTrades uzorka (2026-12-24/25/26) imaju neovisnu Kline potvrdu volumena. Dodatna dana 2026-12-22 i 2026-12-23 strukturno su valjana; SOL se volumenski podudara za oba dana, dok BTC ima dokumentirane, još nerazjašnjene Kline razlike. Zasebna sedmodnevna 1m Kline serija (20–26.12.) prošla je checksum/CRC, provjeru 1.440 minuta po danu i točnu dnevnu usporedbu s 1d Kline. bookDepth uzorak je koristan samo kao gruba postotna dubina. Nema potvrđenog povijesnog punog L2 izvora i nema tržišnog/strategijskog rezultata. Postojeće strategije i PAPER postavke nisu mijenjane.